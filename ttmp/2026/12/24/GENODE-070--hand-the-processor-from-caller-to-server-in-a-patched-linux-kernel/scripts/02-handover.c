/* What does the handover change? Runs as /init of a guest with the patched kernel.
 *
 * Unlike 02-costs.c of GENODE-069 this does not tie the processes to processors, because the
 * choice of the processor is what we want to see. The variants alternate within one boot. */
#define _GNU_SOURCE
#include "gcap.h"
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/prctl.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define DO(x) ({ long r_ = (long)(x); if (r_ < 0) { printf("line %d: %s: %s\n", __LINE__, #x, strerror(errno)); fflush(stdout); _exit(1); } r_; })
enum { ROUNDS = 4, MAX_CALLERS = 8, MAX_HOGS = 8, SAMPLES = 400000 };
#define WARM_NS 20000000ull
#define TIME_NS 300000000ull

static struct {
    _Atomic uint32_t count[MAX_CALLERS];
    _Atomic uint64_t hog_ns[MAX_HOGS];
    _Atomic uint32_t ball;
    _Atomic uint32_t runner;               /* which pair ran last. Useful on one processor only */
    _Atomic uint32_t served[MAX_CALLERS], next[MAX_CALLERS];
    uint32_t ns[MAX_CALLERS][SAMPLES];
} *shared;

static uint64_t clock_ns(clockid_t c)
{
    struct timespec t;
    clock_gettime(c, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static uint64_t now(void) { return clock_ns(CLOCK_MONOTONIC); }
static void pin(int cpu)
{
    cpu_set_t set;
    CPU_ZERO(&set); CPU_SET(cpu, &set);
    DO(sched_setaffinity(0, sizeof set, &set));
}
static int smaller(void const *a, void const *b)
{
    uint32_t x = *(uint32_t const *)a, y = *(uint32_t const *)b;
    return (x > y) - (x < y);
}
static pid_t child(void)
{
    fflush(stdout);
    pid_t p = DO(fork());
    if (!p) prctl(PR_SET_PDEATHSIG, SIGKILL);
    return p;
}
static void end(pid_t p) { kill(p, SIGKILL), waitpid(p, NULL, 0); }

static void serve(unsigned who, int s, uint32_t ep, unsigned work_ns)
{
    uint32_t in = 0, out = 0;
    for (struct gcap_serve v = {.endpoint = ep};;) {
        v.wait = 1, v.answer_to = v.from;
        v.out = (struct gcap_message){.data = (uintptr_t)&out, .size = 4};
        v.in = (struct gcap_message){.data = (uintptr_t)&in, .size = 4};
        DO(ioctl(s, GCAP_SERVE, &v));
        if (atomic_exchange(&shared->runner, who) == who) shared->next[who]++;
        shared->served[who]++;
        if (work_ns) for (uint64_t t = now() + work_ns; now() < t;);
        out = in + 1;
    }
}
/* Calls for a fixed time and stores how long each call took. */
static void calls(unsigned who, int s, uint32_t handle)
{
    uint64_t start = now(), t = start;
    uint32_t n = 0;
    for (uint32_t i = 0; t < start + WARM_NS + TIME_NS; i++) {
        uint32_t x = i;
        uint64_t before = now();
        if (s >= 0) {
            atomic_store(&shared->runner, who);
            struct gcap_call c = {.handle = handle, .out = {.data = (uintptr_t)&x, .size = 4}, .in = {.data = (uintptr_t)&x, .size = 4}};
            DO(ioctl(s, GCAP_CALL, &c));
        } else { /* two processes that give the processor to each other: the lower limit */
            atomic_store(&shared->ball, 1);
            while (atomic_load(&shared->ball)) sched_yield();
            x++;
        }
        t = now();
        if (x != i + 1) printf("wrong answer\n"), _exit(1);
        if (before > start + WARM_NS && n < SAMPLES) shared->ns[who][n++] = (uint32_t)(t - before);
    }
    atomic_store(&shared->count[who], n);
}

static struct situation {
    char const *name;
    unsigned pairs, callers, work_ns, hogs;
    int cpu; /* tie everything to it, unless negative */
    int yield;
} const all[] = {
    {"limit",   1, 1, 0, 0, 1, 1},      /* no gcap, sched_yield() between two processes */
    {"one-cpu", 1, 1, 0, 0, 1, 0},      /* as in GENODE-069 */
    {"shared",  1, 1, 0, 1, 1, 0},      /* one processor, and a third process that calculates there */
    {"free",    1, 1, 0, 0, -1, 0},     /* the scheduler chooses */
    {"busy",    1, 1, 0, 4, -1, 0},     /* and as many calculating processes as processors */
    {"work",    1, 1, 50000, 0, -1, 0}, /* the server works for 50 us */
    {"workbusy",1, 1, 50000, 4, -1, 0},
    {"pairs",   4, 1, 0, 0, -1, 0},     /* four callers with a server each */
    {"chains",  4, 1, 0, 0, 1, 0},      /* the same on one processor */
    {"chains8", 8, 1, 5000, 0, -1, 0},  /* eight of them that also work for 5 us, on four processors */
    {"six",     1, 6, 0, 0, -1, 0},     /* six callers, one server */
    {"sixwork", 1, 6, 10000, 0, -1, 0},
};

static int measure(struct situation const *a, int mode)
{
    pid_t server[MAX_CALLERS], caller[MAX_CALLERS], hog[MAX_HOGS];
    int core[MAX_CALLERS], user[MAX_CALLERS], status, failed = 0;
    unsigned const callers = a->pairs * a->callers;
    memset(shared, 0, offsetof(__typeof__(*shared), ns));
    int f = DO(open("/sys/module/gcap/parameters/handover", O_WRONLY));
    char m = (char)('0' + mode);
    DO(write(f, &m, 1)), close(f);

    for (unsigned i = 0; i < a->hogs; i++)
        if (!(hog[i] = child())) {
            if (a->cpu >= 0) pin(a->cpu);
            for (;;) {
                for (volatile int k = 0; k < 20000; k++);
                atomic_store(&shared->hog_ns[i], clock_ns(CLOCK_PROCESS_CPUTIME_ID));
            }
        }
    if (a->hogs) usleep(20000);
    for (unsigned i = 0; i < a->pairs; i++) {
        uint32_t ep = 0;
        if (a->yield) core[i] = -1;
        else DO(core[i] = open("/dev/gcap", O_RDWR | O_CLOEXEC)), DO(ioctl(core[i], GCAP_ENDPOINT, &ep));
        if (!(server[i] = child())) {
            if (a->cpu >= 0) pin(a->cpu);
            if (!a->yield) serve(i, core[i], ep, a->work_ns);
            for (;;) { while (!atomic_load(&shared->ball)) sched_yield(); atomic_store(&shared->ball, 0); }
        }
        for (unsigned k = i * a->callers; k < (i + 1) * a->callers; k++) {
            struct gcap_object o = {.endpoint = ep, .badge = k};
            struct gcap_grant g = {0};
            user[k] = -1;
            if (!a->yield) {
                DO(user[k] = open("/dev/gcap", O_RDWR | O_CLOEXEC));
                DO(ioctl(core[i], GCAP_OBJECT, &o));
                g.session = user[k], g.handle = o.handle;
                DO(ioctl(core[i], GCAP_GRANT, &g));
            }
            if (!(caller[k] = child())) {
                if (a->cpu >= 0) pin(a->cpu);
                calls(k, user[k], g.there);
                _exit(0);
            }
        }
    }
    uint64_t before = 0, after = 0, start = now();
    for (unsigned i = 0; i < a->hogs; i++) before += atomic_load(&shared->hog_ns[i]);
    for (unsigned k = 0; k < callers; k++) waitpid(caller[k], &status, 0), failed |= status;
    uint64_t wall = now() - start;
    for (unsigned i = 0; i < a->hogs; i++) after += atomic_load(&shared->hog_ns[i]);
    for (unsigned i = 0; i < a->pairs; i++) end(server[i]);
    for (unsigned i = 0; i < a->hogs; i++) end(hog[i]);
    for (unsigned i = 0; i < a->pairs; i++) if (core[i] >= 0) close(core[i]);
    uint32_t n = 0;
    double served = 0, next = 0;
    for (unsigned i = 0; i < a->pairs; i++) served += shared->served[i], next += shared->next[i];
    for (unsigned k = 0; k < callers; k++) {
        if (user[k] >= 0) close(user[k]);
        uint32_t c = atomic_load(&shared->count[k]);
        memmove(shared->ns[0] + n, shared->ns[k], c * sizeof(uint32_t));
        n += c;
    }
    if (failed || !n) return printf("HANDOVER %s %d failed\n", a->name, mode), 1;
    qsort(shared->ns[0], n, sizeof(uint32_t), smaller);
    uint32_t const *v = shared->ns[0];
    printf("HANDOVER %-8s mode %d  p50 %8.2f  p99 %8.2f  p999 %8.2f  max %8.0f us  %8.0f calls/s  hogs %5.1f %%  next %5.1f %%\n", a->name, mode,
           v[n / 2] / 1e3, v[n - 1 - n / 100] / 1e3, v[n - 1 - n / 1000] / 1e3, v[n - 1] / 1e3, n / (TIME_NS / 1e9),
           a->hogs ? 100.0 * (double)(after - before) / (double)wall / (a->cpu >= 0 ? 1 : (double)sysconf(_SC_NPROCESSORS_ONLN)) : 0,
           a->cpu >= 0 && a->pairs > 1 && served > 0 ? 100 * next / served : 0);
    return 0;
}

int main(void)
{
    if (getpid() != 1) return puts("only as /init of a guest"), 2;
    int failed = 0;
    setvbuf(stdout, NULL, _IOLBF, 0);
    mount("proc", "/proc", "proc", 0, NULL);
    mount("sysfs", "/sys", "sysfs", 0, NULL);
    mount("devtmpfs", "/dev", "devtmpfs", 0, NULL);
    shared = mmap(NULL, sizeof *shared, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS | MAP_POPULATE, -1, 0);
    DO(syscall(SYS_finit_module, DO(open("/kmod/gcap.ko", O_RDONLY | O_CLOEXEC)), "", 0));
    static char const *const flaws[] = {"retbleed", "spec_rstack_overflow", "spectre_v2", "spectre_v1", "meltdown", "mds"};
    for (unsigned i = 0; i < sizeof flaws / sizeof flaws[0]; i++) {
        char path[96], text[256] = "";
        snprintf(path, sizeof path, "/sys/devices/system/cpu/vulnerabilities/%s", flaws[i]);
        FILE *f = fopen(path, "r");
        if (f && fgets(text, sizeof text, f)) printf("FLAW %s: %s", flaws[i], text);
        if (f) fclose(f);
    }
    int modes = getenv("MODES") ? atoi(getenv("MODES")) : 3; /* 2 without the experiment */
    char const *only = getenv("ONLY"); /* from the command line of the kernel: a,b,c */
    for (int round = 0; round < ROUNDS; round++)
        for (unsigned i = 0; i < sizeof all / sizeof all[0]; i++) {
            char name[32];
            snprintf(name, sizeof name, ",%s,", all[i].name);
            if (only && !strstr(only, name)) continue;
            for (int k = 0; k < (all[i].yield ? 1 : modes); k++)
                failed |= measure(&all[i], (round + k) % modes); /* not always in the same order */
        }
    printf("HANDOVER_%s\n", failed ? "FAIL" : "PASS");
    sync();
    reboot(RB_POWER_OFF);
}
