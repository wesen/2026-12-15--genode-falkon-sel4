// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "lab.h"
#include "loader.h"
#include <errno.h>
#include <getopt.h>
#include <limits.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

static volatile sig_atomic_t interrupted;
static void interrupted_by(int sig)
{
    interrupted = sig;
}
static void help(void)
{
    puts("caprpc [--transport slot|packet|device] [--policy fair|tracked|fifo|head|shadow|donate]\n"
         "   --samples N (50000)   --warmup N (2000)    --cpu N (first allowed)\n"
         "   --depth N (1..8)      --work-ns N per server  --probe  --trace\n"
         "   --quota-us N (1000)   --period-us N (10000)  --slice-us N (500)\n"
         "   --timeout-ms N (5000) per call  --run-seconds N (120) total\n"
         "   --raw FILE    --object BPF_ELF     --inspect-bpf\n"
         "   --detach (after warmup)   --kill-role N   --stall-role N\n"
         "Policies fifo through donate require caprpc-scx and a Linux 6.18 lab VM.");
}
static unsigned number(const char *s, unsigned min, unsigned max)
{
    char *end;
    errno = 0;
    unsigned long val = strtoul(s, &end, 10);
    if (!*s || *end || errno || val < min || val > max || *s == '-') {
        fprintf(stderr, "bad number '%s' (range %u..%u)\n", s, min, max);
        exit(2);
    }
    return val;
}
static void parse_args(int argc, char **argv, struct config *c)
{
    cpu_set_t allowed;
    if (sched_getaffinity(0, sizeof allowed, &allowed)) {
        perror("affinity");
        exit(2);
    }
    unsigned cpu = 0;
    while (cpu < CPU_SETSIZE && !CPU_ISSET(cpu, &allowed))
        cpu++;
    *c = (struct config){.sched = {.depth = 1, .cpu = cpu, .quota_ns = 1000000, .slice_ns = 500000},
                         .samples = 50000,
                         .warm = 2000,
                         .timeout_ms = 5000,
                         .run_seconds = 120,
                         .period_ns = 10000000,
                         .object = "build/caprpc.bpf.o"};
    static const struct option opts[] = {{"transport", 1, 0, 't'},   {"policy", 1, 0, 'p'},
                                         {"samples", 1, 0, 'n'},     {"warmup", 1, 0, 'w'},
                                         {"depth", 1, 0, 'd'},       {"cpu", 1, 0, 'c'},
                                         {"trace", 0, 0, 'X'},       {"probe", 0, 0, 'b'},
                                         {"quota-us", 1, 0, 'q'},    {"period-us", 1, 0, 'r'},
                                         {"slice-us", 1, 0, 's'},    {"timeout-ms", 1, 0, 'T'},
                                         {"run-seconds", 1, 0, 'l'}, {"work-ns", 1, 0, 'W'},
                                         {"raw", 1, 0, 'o'},         {"detach", 0, 0, 'D'},
                                         {"kill-role", 1, 0, 'k'},   {"stall-role", 1, 0, 'a'},
                                         {"object", 1, 0, 'f'},      {"inspect-bpf", 0, 0, 'i'},
                                         {"help", 0, 0, 'h'},        {0, 0, 0, 0}};
    int opt, show = 0;
    while ((opt = getopt_long(argc, argv, "h", opts, NULL)) != -1) {
        switch (opt) {
        case 't':
            if (!strcmp(optarg, "slot"))
                c->kind = SLOT;
            else if (!strcmp(optarg, "packet"))
                c->kind = PACKET;
            else if (!strcmp(optarg, "device"))
                c->kind = DEVICE;
            else
                goto invalid;
            break;
        case 'p': {
            unsigned p;
            for (p = 0; p <= DONATE; p++)
                if (!strcmp(policy_name(p), optarg))
                    break;
            if (p > DONATE)
                goto invalid;
            c->sched.policy = p;
            break;
        }
        case 'n':
            c->samples = number(optarg, 1, 5000000);
            break;
        case 'w':
            c->warm = number(optarg, 0, 1000000);
            break;
        case 'd':
            c->sched.depth = number(optarg, 1, MAX_DEPTH);
            break;
        case 'c':
            c->sched.cpu = number(optarg, 0, CPU_SETSIZE - 1);
            break;
        case 'X':
            c->trace = 1;
            break;
        case 'b':
            c->probe = c->sched.has_probe = 1;
            break;
        case 'q':
            c->sched.quota_ns = 1000ULL * number(optarg, 0, 10000000);
            break;
        case 'r':
            c->period_ns = 1000ULL * number(optarg, 1, 10000000);
            break;
        case 's':
            c->sched.slice_ns = 1000ULL * number(optarg, 1, 20000);
            break;
        case 'W':
            c->work_ns = number(optarg, 0, 1000000000);
            break;
        case 'T':
            c->timeout_ms = number(optarg, 1, 600000);
            break;
        case 'l':
            c->run_seconds = number(optarg, 1, 86400);
            break;
        case 'o':
            c->raw = optarg;
            break;
        case 'D':
            c->detach = 1;
            break;
        case 'k':
            c->kill_role = number(optarg, 1, MAX_DEPTH);
            break;
        case 'a':
            c->stall_role = number(optarg, 1, MAX_DEPTH);
            break;
        case 'f':
            c->object = optarg;
            break;
        case 'i':
            show = 1;
            break;
        case 'h':
            help();
            exit(0);
        default:
            goto invalid;
        }
    }
    if ((c->trace && c->sched.policy < FIFO) || optind != argc || c->sched.cpu >= CPU_SETSIZE ||
        !CPU_ISSET(c->sched.cpu, &allowed) || c->sched.quota_ns > c->period_ns ||
        c->kill_role > (int)c->sched.depth || c->stall_role > (int)c->sched.depth ||
        (c->detach && (c->sched.policy < FIFO || !c->warm)))
        goto invalid;
    if (show)
        exit(inspect(c->object));
    return;
invalid:
    fprintf(stderr, "invalid settings or CPU outside affinity mask. See --help\n");
    exit(2);
}

/* Hold every PID until after detach, even across early child failure. */
static int monitor(struct lab *l, struct loader *ld, pid_t *pid, unsigned n)
{
    struct shared *m = l->m;
    int scx = l->cfg.sched.policy >= FIFO;
    int detached = 0;
    uint64_t end = now_ns() + l->cfg.run_seconds * 1000000000ULL;
    atomic_store(&m->gate, 1);
    wake(&m->gate, INT_MAX);
    while (!interrupted) {
        unsigned finished = 0;
        for (unsigned i = 0; i < MEMBERS; i++) {
            if (!pid[i])
                continue;
            siginfo_t info = {0};
            if (waitid(P_PID, pid[i], &info, WEXITED | WNOHANG | WNOWAIT)) {
                if (errno == EINTR)
                    continue;
                perror("waitid");
                return -1;
            }
            if (!info.si_pid)
                continue;
            if (info.si_code != CLD_EXITED || info.si_status) {
                fprintf(stderr, "role %u failed, code=%d status=%d\n", i, info.si_code,
                        info.si_status);
                return -1;
            }
            finished++;
        }
        if (finished == n) {
            if (scx && !detached && !scx_active()) {
                fprintf(stderr, "unexpected scheduler fallback\n");
                return -1;
            }
            if (l->cfg.detach && !detached)
                return -1;
            return 0;
        }
        if (atomic_load(&m->gate) == 1 && atomic_load(&m->ready) == n) {
            ctx_init(&m->ctx, now_ns(), l->cfg.period_ns, l->cfg.sched.quota_ns);
            atomic_store(&m->gate, 2);
            wake(&m->gate, INT_MAX);
        }
        if (atomic_load(&m->detach) == 1) {
            if (!scx_active())
                return -1;
            scx_detach(ld);
            if (scx_active()) {
                fprintf(stderr, "detach did not unregister the scheduler\n");
                return -1;
            }
            detached = 1;
            atomic_store(&m->detach, 2);
            wake(&m->detach, 1);
        }
        uint64_t until = atomic_load(&m->deadline);
        uint64_t now = now_ns();
        if (now > end || (until && now >= until && atomic_load(&m->deadline) == until)) {
            fprintf(stderr, "supervisor deadline exceeded\n");
            return -1;
        }
        usleep(2000);
    }
    fprintf(stderr, "interrupted by signal %d\n", interrupted);
    return -1;
}
int main(int argc, char **argv)
{
    struct lab l = {.parent = getpid()};
    parse_args(argc, argv, &l.cfg);
    struct loader ld = {0};
    size_t size = sizeof(*l.m) + sizeof(uint64_t) * l.cfg.samples;
    int scx = l.cfg.sched.policy >= FIFO, rc = 1;
    l.m = mmap(NULL, size, PROT_WRITE | PROT_READ, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (l.m == MAP_FAILED) {
        perror("shared state");
        return 1;
    }
    memset(l.m, 0, size);
    if (scx) {
        if (scx_open(&ld, l.cfg.object, &l.s, l.cfg.trace))
            goto end;
    } else {
        l.s = mmap(NULL, sizeof *l.s, PROT_WRITE | PROT_READ, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
        if (l.s == MAP_FAILED) {
            perror("policy state");
            return 1;
        }
    }
    l.s->cfg = l.cfg.sched;
    l.s->credits = BURST;
    l.s->tracing = l.cfg.trace;
    if (channels_init(&l)) {
        perror("channels");
        goto end;
    }
    pid_t pid[MEMBERS] = {0};
    unsigned n = 0;
    signal(SIGINT, interrupted_by);
    signal(SIGTERM, interrupted_by);
    for (unsigned i = 0; i < MEMBERS; i++) {
        if (i > l.cfg.sched.depth && !(i == PROBE && l.cfg.probe))
            continue;
        pid_t child = fork();
        if (child < 0) {
            perror("fork");
            goto stop;
        }
        if (!child)
            worker(&l, i);
        pid[i] = child;
        l.s->role[i].tid = child;
        n++;
    }
    channels_select(&l, -1);
    /* Attach only in the parent, after fork. The link cannot be held by a
     * child. The inherited mappings are intentional for this trusted lab. */
    if (scx && scx_attach(&ld, l.s))
        goto stop;
    if (!monitor(&l, &ld, pid, n))
        rc = 0;
stop:
    if (rc)
        for (unsigned i = 0; i < MEMBERS; i++)
            if (pid[i])
                kill(pid[i], SIGKILL);
    scx_detach(&ld);
    for (unsigned i = 0; i < MEMBERS; i++)
        if (pid[i]) {
            int status;
            while (waitpid(pid[i], &status, 0) < 0 && errno == EINTR) {
            }
        }
    if (!rc)
        rc = report(&l);
    else
        ctx_cancel(&l.m->ctx, l.s, l.m->ctx.call);
end:
    if (scx)
        scx_close(&ld, l.s);
    else if (l.s)
        munmap(l.s, sizeof *l.s);
    munmap(l.m, size);
    return rc;
}
