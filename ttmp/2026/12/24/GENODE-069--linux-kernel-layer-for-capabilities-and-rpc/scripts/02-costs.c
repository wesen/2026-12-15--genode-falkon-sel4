/* What does one call and its answer cost between two processes?
 *
 *   costs socket slot genode genode-kept      without privileges, on any Linux
 *   as /init in a guest                       also /dev/caprpc, /dev/gcap and Binder
 *
 * genode does what repos/base-linux/src/lib/base/ipc.cc does for each call: a new pair of
 * sockets for the answer, one end of it sent along, epoll in the server.
 * genode-kept sends the socket for the answer once and keeps it. */
#define _GNU_SOURCE
#include "caprpc_uapi.h"
#include "gcap.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/android/binder.h>
#include <linux/android/binderfs.h>
#include <linux/futex.h>
#include <sched.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/epoll.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/prctl.h>
#include <sys/reboot.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { WARM = 2000, N = 30000 };
#define DO(x) ({ long r_ = (long)(x); if (r_ < 0) { fprintf(stderr, "line %d: %s: %s\n", __LINE__, #x, strerror(errno)); _exit(1); } r_; })

static uint64_t now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

/* Each mechanism: prepare() before the fork, begin(server) after it, call() in the client,
 * serve() answers one call in the server. The answer is the request plus one. */
static int fd[2];

/* --- one connected pair of sockets --- */
static void socket_prepare(void) { DO(socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0, fd)); }
static uint32_t socket_call(uint32_t x) { DO(send(fd[0], &x, 4, 0)); DO(recv(fd[0], &x, 4, 0)); return x; }
static void socket_serve(void) { uint32_t x; DO(recv(fd[1], &x, 4, 0)); x++; DO(send(fd[1], &x, 4, 0)); }

/* --- shared memory and futex. No kernel object says who calls. --- */
static struct { _Atomic uint32_t turn; uint32_t data; } *slot;
static void slot_prepare(void)
{
    slot = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    atomic_store(&slot->turn, 0);
}
static void slot_pass(uint32_t to)
{
    atomic_store_explicit(&slot->turn, to, memory_order_release);
    syscall(SYS_futex, &slot->turn, FUTEX_WAKE, 1, NULL, NULL, 0);
}
static void slot_wait(uint32_t me)
{
    uint32_t seen;
    while ((seen = atomic_load_explicit(&slot->turn, memory_order_acquire)) != me)
        syscall(SYS_futex, &slot->turn, FUTEX_WAIT, seen, NULL, NULL, 0);
}
static uint32_t slot_call(uint32_t x) { slot->data = x; slot_pass(1); slot_wait(0); return slot->data; }
static void slot_serve(void) { slot_wait(1); slot->data++; slot_pass(0); }

/* --- Genode on Linux --- */
struct genode { unsigned long word; size_t caps; unsigned long badges[4]; uint32_t x; };
static int object[2], poll_fd, kept[2] = {-1, -1};
static void genode_send(int to, struct genode *m, int pass)
{
    struct iovec v = {m, sizeof *m};
    char control[CMSG_SPACE(sizeof(int))] = {0};
    struct msghdr h = {.msg_iov = &v, .msg_iovlen = 1};
    if (pass >= 0) {
        h.msg_control = control;
        h.msg_controllen = sizeof control;
        struct cmsghdr *c = CMSG_FIRSTHDR(&h);
        *c = (struct cmsghdr){.cmsg_level = SOL_SOCKET, .cmsg_type = SCM_RIGHTS, .cmsg_len = CMSG_LEN(sizeof(int))};
        memcpy(CMSG_DATA(c), &pass, sizeof pass);
    }
    DO(sendmsg(to, &h, 0));
}
static int genode_receive(int from, struct genode *m, int flags)
{
    struct iovec v = {m, sizeof *m};
    char control[CMSG_SPACE(5 * sizeof(int))];
    struct msghdr h = {.msg_iov = &v, .msg_iovlen = 1, .msg_control = control, .msg_controllen = sizeof control};
    DO(recvmsg(from, &h, flags | MSG_CMSG_CLOEXEC));
    struct cmsghdr *c = CMSG_FIRSTHDR(&h);
    int got = -1;
    if (c) memcpy(&got, CMSG_DATA(c), sizeof got);
    return got;
}
static void genode_prepare(void) { DO(socketpair(AF_UNIX, SOCK_DGRAM | SOCK_CLOEXEC, 0, object)); }
static void genode_begin(int server)
{
    kept[0] = kept[1] = -1;
    if (!server) return;
    struct epoll_event e = {.events = EPOLLIN, .data.fd = object[1]};
    DO(poll_fd = epoll_create1(EPOLL_CLOEXEC));
    DO(epoll_ctl(poll_fd, EPOLL_CTL_ADD, object[1], &e));
}
static uint32_t genode_call(uint32_t x)
{
    int answer[2];
    struct genode m = {.x = x};
    DO(socketpair(AF_UNIX, SOCK_DGRAM | SOCK_CLOEXEC, 0, answer));
    genode_send(object[0], &m, answer[1]);
    genode_receive(answer[0], &m, 0);
    close(answer[0]);
    close(answer[1]);
    return m.x;
}
static int genode_next(struct genode *m)
{
    struct epoll_event e;
    DO(epoll_wait(poll_fd, &e, 1, -1));
    return genode_receive(e.data.fd, m, MSG_DONTWAIT);
}
static void genode_serve(void)
{
    struct genode m;
    int answer = genode_next(&m);
    m.x++;
    genode_send(answer, &m, -1);
    close(answer);
}
static uint32_t kept_call(uint32_t x)
{
    struct genode m = {.x = x};
    int first = kept[0] < 0;
    if (first) DO(socketpair(AF_UNIX, SOCK_DGRAM | SOCK_CLOEXEC, 0, kept));
    genode_send(object[0], &m, first ? kept[1] : -1);
    genode_receive(kept[0], &m, 0);
    return m.x;
}
static void kept_serve(void)
{
    struct genode m;
    int got = genode_next(&m);
    if (got >= 0) kept[1] = got;
    m.x++;
    genode_send(kept[1], &m, -1);
}

/* --- /dev/caprpc --- */
static uint64_t handle;
static void device_prepare(void)
{
    for (int i = 0; i < 2; i++) DO(fd[i] = open("/dev/caprpc", O_RDWR | O_CLOEXEC));
    struct cap_msg m = {.target_fd = fd[0], .badge = 91};
    DO(ioctl(fd[1], CAP_MINT, &m));
    handle = m.handle;
}
static uint32_t device_call(uint32_t x)
{
    struct cap_msg m = {.handle = handle, .word = x, .deadline_ns = now() + 10000000000};
    DO(ioctl(fd[0], CAP_CALL, &m));
    return m.word;
}
static void device_serve(void)
{
    struct cap_msg m = {.deadline_ns = now() + 10000000000};
    DO(ioctl(fd[1], CAP_RECV, &m));
    if (m.badge != 91) _exit(1);
    struct cap_msg r = {.token = m.token, .word = m.word + 1};
    DO(ioctl(fd[1], CAP_REPLY, &r));
}

/* --- /dev/gcap. As with Binder, one system call answers and waits. --- */
static uint32_t gcap_ep, gcap_handle, gcap_token, gcap_word;
static void gcap_prepare(void)
{
    for (int i = 0; i < 2; i++) DO(fd[i] = open("/dev/gcap", O_RDWR | O_CLOEXEC));
    struct gcap_object o = {.badge = 91};
    struct gcap_grant g = {.session = fd[0]};
    DO(ioctl(fd[1], GCAP_ENDPOINT, &gcap_ep));
    o.endpoint = gcap_ep;
    DO(ioctl(fd[1], GCAP_OBJECT, &o));
    g.handle = o.handle;
    DO(ioctl(fd[1], GCAP_GRANT, &g));
    gcap_handle = g.there;
    gcap_token = 0;
}
static uint32_t gcap_do_call(uint32_t x)
{
    struct gcap_call c = {.handle = gcap_handle, .out = {.data = (uintptr_t)&x, .size = 4}, .in = {.data = (uintptr_t)&x, .size = 4}};
    DO(ioctl(fd[0], GCAP_CALL, &c));
    return x;
}
static void gcap_exchange(int wait)
{
    uint32_t in = 0;
    struct gcap_serve v = {.endpoint = gcap_ep, .wait = wait, .answer_to = gcap_token,
        .out = {.data = (uintptr_t)&gcap_word, .size = 4}, .in = {.data = (uintptr_t)&in, .size = 4}};
    DO(ioctl(fd[1], GCAP_SERVE, &v));
    if (wait && v.badge != 91) _exit(1);
    gcap_token = v.from, gcap_word = in + 1;
}
static void gcap_answer_and_wait(void) { gcap_exchange(1); }
static void gcap_finish(void) { gcap_exchange(0); }

/* --- Binder. The answer and the wait for the next call are one system call. --- */
#define BINDER "/dev/binderfs/binder"
static int binder;
static binder_uintptr_t used; /* buffer of the last message */
static uint32_t out_word;
static int answering;
static void binder_begin(int server)
{
    DO(binder = open(BINDER, O_RDWR | O_CLOEXEC));
    if (mmap(NULL, 128 * 1024, PROT_READ, MAP_PRIVATE | MAP_NORESERVE, binder, 0) == MAP_FAILED) DO(-1);
    used = answering = 0;
    if (!server) return;
    DO(ioctl(binder, BINDER_SET_CONTEXT_MGR, 0));
    uint32_t enter = BC_ENTER_LOOPER;
    struct binder_write_read b = {.write_buffer = (uintptr_t)&enter, .write_size = 4};
    DO(ioctl(binder, BINDER_WRITE_READ, &b));
}
static uint32_t binder_exchange(uint32_t command, uint32_t x, int send, uint32_t until)
{
    char w[128], r[512];
    size_t n = 0;
    out_word = x;
    if (used) {
        uint32_t c = BC_FREE_BUFFER;
        memcpy(w, &c, 4), memcpy(w + 4, &used, sizeof used), n = 4 + sizeof used;
        used = 0;
    }
    if (send) {
        struct binder_transaction_data t = {.data_size = 4, .data.ptr.buffer = (uintptr_t)&out_word};
        memcpy(w + n, &command, 4), memcpy(w + n + 4, &t, sizeof t), n += 4 + sizeof t;
    }
    struct binder_write_read b = {.write_buffer = (uintptr_t)w, .write_size = n};
    for (;;) {
        b.read_buffer = (uintptr_t)r, b.read_size = sizeof r, b.read_consumed = 0;
        DO(ioctl(binder, BINDER_WRITE_READ, &b));
        for (char *p = r; p < r + b.read_consumed;) {
            uint32_t c;
            memcpy(&c, p, 4), p += 4;
            if (c == until) {
                struct binder_transaction_data t;
                memcpy(&t, p, sizeof t);
                used = t.data.ptr.buffer;
                return *(uint32_t *)used;
            }
            if (c != BR_NOOP && c != BR_TRANSACTION_COMPLETE && c != BR_SPAWN_LOOPER) {
                fprintf(stderr, "binder answered %#x\n", c);
                _exit(1);
            }
        }
    }
}
static uint32_t binder_call(uint32_t x) { return binder_exchange(BC_TRANSACTION, x, 1, BR_REPLY); }
static uint32_t pending;
static void binder_serve(void)
{
    pending = binder_exchange(BC_REPLY, pending + 1, answering, BR_TRANSACTION);
    answering = 1;
}
static void binder_finish(void) /* the last answer */
{
    char w[4 + sizeof(struct binder_transaction_data)];
    uint32_t c = BC_REPLY, x = pending + 1;
    struct binder_transaction_data t = {.data_size = 4, .data.ptr.buffer = (uintptr_t)&x};
    memcpy(w, &c, 4), memcpy(w + 4, &t, sizeof t);
    struct binder_write_read b = {.write_buffer = (uintptr_t)w, .write_size = sizeof w};
    DO(ioctl(binder, BINDER_WRITE_READ, &b));
}

static struct mechanism {
    char const *name;
    void (*prepare)(void), (*begin)(int);
    uint32_t (*call)(uint32_t);
    void (*serve)(void), (*finish)(void);
} const all[] = {
    {"slot", slot_prepare, 0, slot_call, slot_serve, 0},
    {"socket", socket_prepare, 0, socket_call, socket_serve, 0},
    {"genode", genode_prepare, genode_begin, genode_call, genode_serve, 0},
    {"genode-kept", genode_prepare, genode_begin, kept_call, kept_serve, 0},
    {"caprpc", device_prepare, 0, device_call, device_serve, 0},
    {"gcap", gcap_prepare, 0, gcap_do_call, gcap_answer_and_wait, gcap_finish},
    {"binder", 0, binder_begin, binder_call, binder_serve, binder_finish},
};

static void pin(int cpu)
{
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu, &set);
    DO(sched_setaffinity(0, sizeof set, &set));
}
static int smaller(void const *a, void const *b)
{
    uint64_t x = *(uint64_t const *)a, y = *(uint64_t const *)b;
    return (x > y) - (x < y);
}
/* where: both on one processor, on two, or on one that a third process keeps busy */
static int measure(struct mechanism const *m, int server_cpu, char const *where, int busy)
{
    static uint64_t ns[N];
    int const count = busy ? 3000 : N, warm = busy ? 100 : WARM;
    int ready[2], status;
    char c = 0;
    DO(pipe(ready));
    if (m->prepare) m->prepare();
    fflush(stdout);
    pid_t competitor = busy ? DO(fork()) : 0;
    if (busy && !competitor) {
        prctl(PR_SET_PDEATHSIG, SIGKILL);
        pin(0);
        for (;;) __asm__ volatile("");
    }
    pid_t client = DO(fork());
    if (!client) {
        prctl(PR_SET_PDEATHSIG, SIGKILL);
        pid_t server = DO(fork());
        if (!server) {
            prctl(PR_SET_PDEATHSIG, SIGKILL);
            pin(server_cpu);
            if (m->begin) m->begin(1);
            DO(write(ready[1], &c, 1));
            for (int i = 0; i < warm + count; i++) m->serve();
            if (m->finish) m->finish();
            pause(); /* the client may still read the last answer */
        }
        pin(0);
        DO(read(ready[0], &c, 1));
        if (m->begin) m->begin(0);
        struct rusage before, after;
        for (uint32_t i = 0; i < (uint32_t)(warm + count); i++) {
            if (i == (uint32_t)warm) getrusage(RUSAGE_SELF, &before);
            uint64_t start = now();
            uint32_t x = m->call(i);
            uint64_t end = now();
            if (x != i + 1) { fprintf(stderr, "%s: wrong answer\n", m->name); _exit(1); }
            if (i >= (uint32_t)warm) ns[i - warm] = end - start;
        }
        getrusage(RUSAGE_SELF, &after);
        qsort(ns, count, sizeof ns[0], smaller);
        printf("COST %-12s %-9s p50 %6.2f us   p99 %6.2f us   the caller sleeps %.2f and is preempted %.2f times\n", m->name, where, ns[count / 2] / 1e3, ns[count / 100 * 99] / 1e3,
               (double)(after.ru_nvcsw - before.ru_nvcsw) / count, (double)(after.ru_nivcsw - before.ru_nivcsw) / count);
        fflush(stdout);
        kill(server, SIGKILL);
        waitpid(server, &status, 0);
        _exit(0);
    }
    close(ready[0]), close(ready[1]);
    DO(waitpid(client, &status, 0));
    if (busy) kill(competitor, SIGKILL), waitpid(competitor, NULL, 0);
    return status;
}

static void guest(void)
{
    mount("proc", "/proc", "proc", 0, NULL);
    mount("sysfs", "/sys", "sysfs", 0, NULL);
    mount("devtmpfs", "/dev", "devtmpfs", 0, NULL);
    DO(syscall(SYS_finit_module, DO(open("/kmod/caprpc.ko", O_RDONLY | O_CLOEXEC)), "", 0));
    DO(syscall(SYS_finit_module, DO(open("/kmod/gcap.ko", O_RDONLY | O_CLOEXEC)), "", 0));
    mkdir("/dev/binderfs", 0755);
    DO(mount("binder", "/dev/binderfs", "binder", 0, NULL));
    int control = DO(open("/dev/binderfs/binder-control", O_RDONLY | O_CLOEXEC));
    struct binderfs_device device = {.name = "binder"};
    int r = ioctl(control, BINDER_CTL_ADD, &device);
    if (r < 0 && errno != EEXIST) DO(r);
}

int main(int argc, char **argv)
{
    int in_guest = getpid() == 1, failed = 0;
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (in_guest) guest();
    long cpus = sysconf(_SC_NPROCESSORS_ONLN);
    for (int round = 0; round < 3; round++)
        for (unsigned i = 0; i < sizeof all / sizeof all[0]; i++) {
            int wanted = in_guest;
            for (int k = 1; k < argc && !in_guest; k++) wanted |= !strcmp(argv[k], all[i].name);
            if (!wanted) continue;
            failed |= measure(&all[i], 0, "one-cpu", 0);
            if (cpus > 1) failed |= measure(&all[i], cpus > 2 ? 2 : 1, "two-cpus", 0);
            failed |= measure(&all[i], 0, "busy-cpu", 1);
        }
    printf("COSTS_%s\n", failed ? "FAIL" : "PASS");
    if (in_guest) {
        syscall(SYS_delete_module, "caprpc", O_NONBLOCK);
        sync();
        reboot(RB_POWER_OFF);
    }
    return failed;
}
