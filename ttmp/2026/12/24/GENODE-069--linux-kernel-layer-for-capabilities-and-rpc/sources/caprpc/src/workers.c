// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "lab.h"
#include "caprpc_uapi.h"
#include <fcntl.h>
#include <sys/ioctl.h>
#include <errno.h>
#include <limits.h>
#include <linux/futex.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#ifndef SCHED_EXT
#define SCHED_EXT 7
#endif

static uint64_t clock_ns(clockid_t id)
{
    struct timespec ts;
    if (clock_gettime(id, &ts)) {
        perror("clock_gettime");
        _exit(2);
    }
    return (uint64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}
uint64_t now_ns(void)
{
    return clock_ns(CLOCK_MONOTONIC);
}
uint64_t cpu_ns(void)
{
    return clock_ns(CLOCK_THREAD_CPUTIME_ID);
}
static void check(int err, const char *op)
{
    if (!err)
        return;
    dprintf(2, "worker %d: %s: %s\n", getpid(), op, strerror(err));
    _exit(2);
}
_Static_assert(sizeof(_Atomic unsigned) == 4 && ATOMIC_INT_LOCK_FREE == 2 &&
                   ATOMIC_LLONG_LOCK_FREE == 2,
               "requires shared lock-free atomics");
int futex_wait(_Atomic unsigned *p, unsigned v)
{
    int ret = syscall(SYS_futex, p, FUTEX_WAIT, v, NULL, NULL, 0);
    return ret < 0 && errno != EINTR && errno != EAGAIN ? errno : 0;
}
void wake(_Atomic unsigned *p, int n)
{
    if (syscall(SYS_futex, p, FUTEX_WAKE, n, NULL, NULL, 0) < 0)
        check(errno, "futex wake");
}
static void await(_Atomic unsigned *p, unsigned expected)
{
    unsigned seen;
    while ((seen = atomic_load_explicit(p, memory_order_acquire)) < expected)
        check(futex_wait(p, seen), "wait for barrier");
}
int channels_init(struct lab *l)
{
    for (unsigned i = 0; i < l->cfg.sched.depth; i++) {
        struct channel *ch = &l->m->channels[i];
        if (l->cfg.kind == DEVICE) {
            for (int k = 0; k < 2; k++) {
                ch->fd[k] = open("/dev/caprpc", O_RDWR | O_CLOEXEC);
                if (ch->fd[k] < 0)
                    return -1;
            }
            for (unsigned k = 0; k < 2; k++) {
                struct cap_msg m = {.target_fd = ch->fd[0], .badge = 91 + k};
                if (ioctl(ch->fd[1], CAP_MINT, &m))
                    return -1;
                ch->handle[k] = m.handle;
            }
        }
        if (l->cfg.kind == PACKET && socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0, ch->fd))
            return -1;
    }
    return 0;
}
void channels_select(struct lab *l, int role)
{
    for (int i = 0; i < (int)l->cfg.sched.depth; i++) {
        struct channel *ch = &l->m->channels[i];
        if (l->cfg.kind != SLOT) {
            if (role != i)
                close(ch->fd[0]);
            if (role != i + 1)
                close(ch->fd[1]);
        }
    }
}
/* Each fixed-size message traverses one bidirectional edge. Ownership of
 * the optional sideband context is published before the transport wake. */
static void put(struct lab *l, unsigned edge, int reply, uint32_t x)
{
    struct channel *ch = &l->m->channels[edge];
    if (l->cfg.kind == DEVICE) {
        struct cap_msg m = {.word = x};
        if (reply) {
            m.token = l->reply;
            if (ioctl(ch->fd[1], CAP_REPLY, &m))
                check(errno, "CAP_REPLY");
        } else {
            m.handle = ch->handle[x & 1u];
            m.deadline_ns = atomic_load(&l->m->deadline);
            if (ioctl(ch->fd[0], CAP_CALL, &m))
                check(errno, "CAP_CALL");
            l->result = m.word;
        }
    } else if (l->cfg.kind == PACKET) {
        ssize_t n;
        do
            n = send(ch->fd[reply], &x, sizeof x, MSG_NOSIGNAL);
        while (n < 0 && errno == EINTR);
        if (n != sizeof x)
            check(n < 0 ? errno : EIO, "send");
    } else {
        ch->payload = x;
        atomic_store_explicit(&ch->turn, !reply, memory_order_release);
        wake(&ch->turn, 1);
    }
}
static uint32_t get(struct lab *l, unsigned edge, int reply)
{
    struct channel *ch = &l->m->channels[edge];
    if (l->cfg.kind == DEVICE) {
        if (reply)
            return l->result;
        struct cap_msg m = {.deadline_ns = now_ns() + l->cfg.run_seconds * 1000000000ULL};
        if (ioctl(ch->fd[1], CAP_RECV, &m))
            check(errno, "CAP_RECV");
        if (m.badge != 91 + (m.word & 1u))
            check(EBADMSG, "wrong trusted badge");
        l->reply = m.token;
        return m.word;
    }
    if (l->cfg.kind == PACKET) {
        uint32_t x;
        ssize_t n;
        do
            n = recv(ch->fd[!reply], &x, sizeof x, MSG_TRUNC);
        while (n < 0 && errno == EINTR);
        if (n != sizeof x)
            check(n < 0 ? errno : EPIPE, "recv");
        return x;
    }
    for (;;) {
        unsigned seen = atomic_load_explicit(&ch->turn, memory_order_acquire);
        if (seen == (unsigned)!reply)
            return ch->payload;
        check(futex_wait(&ch->turn, seen), "futex wait");
    }
}
static struct interval begin(void)
{
    struct interval t;
    t.wall = now_ns();
    t.cpu = cpu_ns();
    return t;
}
static uint64_t charge(struct lab *l, unsigned role, struct interval t)
{
    uint64_t cpu = cpu_ns() - t.cpu, wall = now_ns();
    check(budget_charge(&l->m->ctx.b, role, t.wall, wall, cpu), "budget charge");
    return wall;
}
static void send_to(struct lab *l, unsigned from, unsigned to, uint64_t id, struct interval t,
                    uint32_t x)
{
    int reply = from > to;
    if (l->cfg.sched.policy != FAIR) {
        uint64_t stamp = charge(l, from, t);
        check(ctx_offer(&l->m->ctx, &l->s->role[to], from, to, id, reply, stamp, 100000000ULL),
              "offer");
    }
    put(l, reply ? to : from, reply, x);
}
static uint32_t receive(struct lab *l, unsigned role, int reply, uint64_t id, struct interval *t)
{
    uint32_t x = get(l, reply ? role : role - 1, reply);
    if (l->cfg.sched.policy != FAIR) {
        struct record *r = &l->s->role[role];
        /* The closed-loop topology fixes the expected transfer ordinal. */
        unsigned d = l->cfg.sched.depth;
        uint64_t expected = (id - 1) * 2 * d + (reply ? 2 * d - role : role);
        if (__atomic_load_n(&r->hint.ticket, __ATOMIC_ACQUIRE) != expected)
            check(ESTALE, "transfer generation");
        *t = begin();
        check(ctx_accept(&l->m->ctx, r, role, id, reply, expected, t->wall), "accept");
    }
    return x;
}
static void service(unsigned ns)
{
    if (!ns)
        return;
    uint64_t start = cpu_ns();
    while (cpu_ns() - start < ns)
        __asm__ volatile("" ::: "memory");
}
static void client(struct lab *l)
{
    struct shared *m = l->m;
    unsigned warm = l->cfg.warm;
    if (l->cfg.probe)
        await(&m->probe_ready, 1);
    uint64_t first = 0;
    for (unsigned i = 0; i < warm + l->cfg.samples; i++) {
        if (i == warm && l->cfg.detach) {
            atomic_store(&m->detach, 1);
            await(&m->detach, 2);
        }
        uint64_t id = (uint64_t)i + 1, start = now_ns();
        if (i == warm)
            first = start;
        uint64_t limit = start + l->cfg.timeout_ms * 1000000ULL;
        atomic_store_explicit(&m->deadline, limit, memory_order_release);
        struct interval t = {0};
        if (l->cfg.sched.policy != FAIR) {
            t = begin();
            check(ctx_begin(&m->ctx, id, limit), "begin");
        }
        send_to(l, 0, 1, id, t, i);
        uint32_t x = receive(l, 0, 1, id, &t);
        if (x != i + l->cfg.sched.depth)
            check(EBADMSG, "arithmetic");
        if (l->cfg.sched.policy != FAIR)
            charge(l, 0, t);
        uint64_t stop = now_ns();
        if (stop >= limit)
            check(ETIMEDOUT, "deadline");
        atomic_store(&m->deadline, 0);
        if (i >= warm)
            m->ns[i - warm] = stop - start;
    }
    m->elapsed = now_ns() - first;
    atomic_store(&m->stop, 1);
}
static void server(struct lab *l, unsigned role)
{
    struct interval t = {0};
    for (uint64_t id = 1; id <= l->cfg.warm + l->cfg.samples; id++) {
        uint32_t x = receive(l, role, 0, id, &t);
        if (id == 1 && (int)role == l->cfg.kill_role)
            _exit(44);
        if (id == 1 && (int)role == l->cfg.stall_role)
            for (;;)
                pause();
        service(l->cfg.work_ns);
        if (role < l->cfg.sched.depth) {
            send_to(l, role, role + 1, id, t, x);
            x = receive(l, role, 1, id, &t);
        }
        send_to(l, role, role - 1, id, t, x + 1);
    }
}
static void probe(struct lab *l)
{
    uint64_t last = now_ns(), max = 0, count = 0;
    atomic_store(&l->m->probe_ready, 1);
    wake(&l->m->probe_ready, 1);
    do {
        uint64_t now = now_ns();
        if (now - last > max)
            max = now - last;
        count++;
        last = now;
    } while (!atomic_load_explicit(&l->m->stop, memory_order_relaxed));
    l->m->max_gap = max;
    l->m->progress = count;
}
_Noreturn void worker(struct lab *l, unsigned role)
{
    if (prctl(PR_SET_PDEATHSIG, SIGKILL) || getppid() != l->parent)
        _exit(2);
    char name[16];
    snprintf(name, sizeof name, "rpc_%u", role);
    prctl(PR_SET_NAME, name);
    channels_select(l, role);
    cpu_set_t mask;
    CPU_ZERO(&mask);
    CPU_SET(l->cfg.sched.cpu, &mask);
    if (sched_setaffinity(0, sizeof mask, &mask))
        check(errno, "affinity");
    await(&l->m->gate, 1);
    if (l->cfg.sched.policy >= FIFO) {
        struct sched_param p = {0};
        if (sched_setscheduler(0, SCHED_EXT, &p))
            check(errno, "SCHED_EXT");
        if (sched_getscheduler(0) != SCHED_EXT)
            check(EINVAL, "policy mismatch");
    }
    atomic_fetch_add(&l->m->ready, 1);
    await(&l->m->gate, 2);
    uint64_t start = cpu_ns();
    if (role == PROBE)
        probe(l);
    else if (role)
        server(l, role);
    else
        client(l);
    l->m->cpu_used[role] = cpu_ns() - start;
    _exit(0);
}
