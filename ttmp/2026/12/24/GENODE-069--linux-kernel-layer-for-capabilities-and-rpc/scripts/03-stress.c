/* Tries to break /dev/caprpc. Runs as /init of a guest, never on a real machine.
 * Mistakes in memory or locks are found by the debug kernel, not by this program. */
#define _GNU_SOURCE
#include "caprpc_uapi.h"
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static int failed;
#define CHECK(x) do { if (!(x)) { printf("line %d: not true: %s, errno %d\n", __LINE__, #x, errno); failed = 1; } } while (0)
static uint64_t now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
#define MS 1000000ull
static int session(void) { int f = open("/dev/caprpc", O_RDWR | O_CLOEXEC); CHECK(f >= 0); return f; }
static int cap(int f, unsigned long op, struct cap_msg *m) { return ioctl(f, op, m) ? errno : 0; }
static uint64_t mint(int to, int from, uint64_t badge)
{
    struct cap_msg m = {.target_fd = from, .badge = badge};
    return cap(to, CAP_MINT, &m) ? 0 : m.handle;
}
static int call(int f, uint64_t handle, uint32_t *word, uint64_t wait)
{
    struct cap_msg m = {.handle = handle, .word = *word, .deadline_ns = now() + wait};
    int e = cap(f, CAP_CALL, &m);
    *word = m.word;
    return e;
}
static atomic_int stop;

/* 1. Several callers of one endpoint. Every answer must belong to its question. */
static struct { atomic_ulong right, wrong, busy, other; } *seen;
static void crowd(unsigned callers)
{
    int rx = session(), tx[8];
    uint64_t handles[8];
    pid_t server, client[8];
    memset(seen, 0, sizeof *seen);
    for (unsigned i = 0; i < callers; i++) handles[i] = mint(rx, tx[i] = session(), 100 + i);
    if (!(server = fork()))
        for (;;) {
            struct cap_msg m = {.deadline_ns = now() + 10000 * MS};
            if (cap(rx, CAP_RECV, &m)) continue;
            struct cap_msg r = {.token = m.token, .word = m.word * 16 + (uint32_t)(m.badge - 100)};
            cap(rx, CAP_REPLY, &r);
        }
    uint64_t end = now() + 1500 * MS;
    for (unsigned i = 0; i < callers; i++)
        if (!(client[i] = fork())) {
            for (uint32_t n = 0; now() < end; n++) {
                uint32_t x = n & 0xffffff;
                int e = call(tx[i], handles[i], &x, 1000 * MS);
                if (e == EBUSY) atomic_fetch_add(&seen->busy, 1);
                else if (e) atomic_fetch_add(&seen->other, 1);
                else if (x == (n & 0xffffff) * 16 + i) atomic_fetch_add(&seen->right, 1);
                else atomic_fetch_add(&seen->wrong, 1);
            }
            _exit(0);
        }
    for (unsigned i = 0; i < callers; i++) waitpid(client[i], NULL, 0), close(tx[i]);
    kill(server, SIGKILL), waitpid(server, NULL, 0), close(rx);
    printf("STRESS crowd callers=%u right=%lu refused_as_busy=%lu wrong=%lu other_errors=%lu\n",
           callers, seen->right, seen->busy, seen->wrong, seen->other);
    CHECK(!seen->wrong && !seen->other && seen->right);
}

/* 2. Mint, call, delete and revoke at the same time on the same two sessions. */
static int race_rx, race_tx;
static _Atomic uint64_t shared[16];
static void *racer(void *arg)
{
    unsigned k = (unsigned)(uintptr_t)arg, n = 0;
    while (!atomic_load(&stop)) {
        unsigned i = (n++ * 7 + k) % 16;
        uint32_t x = n;
        struct cap_msg m = {.handle = shared[i]};
        switch (k % 5) {
        case 0: shared[i] = mint(race_rx, race_tx, i); break;
        case 1: cap(race_tx, CAP_DELETE, &m); break;
        case 2: if (n % 64 == 0) ioctl(race_rx, CAP_REVOKE); else usleep(10); break;
        case 3: call(race_tx, shared[i], &x, 2 * MS); break;
        case 4: {
            struct cap_msg r = {.deadline_ns = now() + 2 * MS};
            if (!cap(race_rx, CAP_RECV, &r)) cap(race_rx, CAP_REPLY, &r);
        }
        }
    }
    return NULL;
}
static void race(void)
{
    pthread_t t[15];
    race_rx = session(), race_tx = session();
    atomic_store(&stop, 0);
    for (uintptr_t i = 0; i < 15; i++) pthread_create(&t[i], NULL, racer, (void *)i);
    sleep(4);
    atomic_store(&stop, 1);
    for (int i = 0; i < 15; i++) pthread_join(t[i], NULL);
    close(race_rx), close(race_tx);
    puts("STRESS race done");
}

/* 3. The server dies with a call in its hands, 200 times. The caller must not hang. */
static void dying(void)
{
    uint64_t longest = 0;
    for (int i = 0; i < 200; i++) {
        int rx = session(), tx = session();
        uint64_t h = mint(rx, tx, 1);
        pid_t p = fork();
        if (!p) {
            struct cap_msg m = {.deadline_ns = now() + 5000 * MS};
            close(tx);
            if (i % 2) cap(rx, CAP_RECV, &m);
            else usleep(300);
            _exit(0);
        }
        close(rx);
        uint32_t x = 1;
        uint64_t start = now();
        int e = call(tx, h, &x, 3000 * MS);
        if (now() - start > longest) longest = now() - start;
        CHECK(e == EPIPE);
        waitpid(p, NULL, 0);
        close(tx);
    }
    printf("STRESS dying longest_wait=%lu us\n", longest / 1000);
    CHECK(longest < 1000 * MS);
}

/* 4. A signal ends a call. The late answer must not reach the next call. */
static void nothing(int s) { (void)s; }
static void signals(void)
{
    int rx = session(), tx = session();
    uint64_t h = mint(rx, tx, 1);
    struct sigaction a = {.sa_handler = nothing};
    sigaction(SIGUSR1, &a, NULL);
    pid_t client = getpid(), server = fork();
    if (!server) {
        for (int i = 0; i < 200; i++) {
            struct cap_msg m = {.deadline_ns = now() + 5000 * MS};
            if (cap(rx, CAP_RECV, &m)) _exit(1);
            kill(client, SIGUSR1);
            struct cap_msg next = {.deadline_ns = now() + 5000 * MS};
            if (cap(rx, CAP_RECV, &next)) _exit(2);
            struct cap_msg late = {.token = m.token, .word = 0xdead};
            if (cap(rx, CAP_REPLY, &late) != ESTALE) _exit(3);
            struct cap_msg good = {.token = next.token, .word = next.word + 1};
            if (cap(rx, CAP_REPLY, &good)) _exit(4);
        }
        _exit(0);
    }
    for (uint32_t i = 0; i < 200 && !failed; i++) {
        uint32_t x = i;
        CHECK(call(tx, h, &x, 5000 * MS) == EINTR);
        x = i;
        CHECK(!call(tx, h, &x, 5000 * MS) && x == i + 1);
    }
    int status;
    waitpid(server, &status, 0);
    CHECK(!status);
    close(rx), close(tx);
    puts("STRESS signals done");
}

/* 5. Addresses and arguments that make no sense. */
static void nonsense(void)
{
    int rx = session(), tx = session(), null = open("/dev/null", O_RDWR);
    uint64_t h = mint(rx, tx, 1);
    char *page = mmap(NULL, 8192, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    munmap(page + 4096, 4096);
    CHECK(ioctl(tx, CAP_CALL, page + 4090) && errno == EFAULT);
    CHECK(ioctl(tx, CAP_CALL, NULL) && errno == EFAULT);
    CHECK(!mint(rx, null, 1) && errno == EBADF);
    CHECK(!mint(rx, 999, 1) && errno == EBADF);
    for (uint64_t bad = 1; bad; bad <<= 1) {
        uint32_t x = 1;
        CHECK(call(tx, h ^ bad, &x, MS) == ESTALE);
    }
    unsigned full = 0;
    while (mint(rx, tx, 1)) full++;
    CHECK(errno == ENOSPC && full == CAP_SLOTS - 1);
    /* a session that holds a handle to itself */
    int self = session();
    CHECK(mint(self, self, 1));
    close(self), close(rx), close(tx), close(null);
    puts("STRESS nonsense done");
}

static void leaks(void)
{
    mount("debugfs", "/sys/kernel/debug", "debugfs", 0, NULL);
    int f = open("/sys/kernel/debug/kmemleak", O_RDWR);
    if (f < 0) return;
    for (int i = 0; i < 2; i++) { sleep(6); CHECK(write(f, "scan", 4) == 4); }
    char text[4096];
    ssize_t n = read(f, text, sizeof text - 1);
    text[n > 0 ? n : 0] = 0;
    printf("STRESS leaks %s\n%s", strstr(text, "caprpc") ? "FOUND" : "none in caprpc", text);
    CHECK(!strstr(text, "caprpc"));
}

int main(void)
{
    if (getpid() != 1) return puts("only as /init of a guest"), 2;
    setvbuf(stdout, NULL, _IOLBF, 0);
    mount("proc", "/proc", "proc", 0, NULL);
    mount("sysfs", "/sys", "sysfs", 0, NULL);
    mount("devtmpfs", "/dev", "devtmpfs", 0, NULL);
    seen = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    int module = open("/kmod/caprpc.ko", O_RDONLY | O_CLOEXEC);
    CHECK(!syscall(SYS_finit_module, module, "", 0));
    if (!failed) {
        nonsense();
        crowd(1), crowd(2), crowd(6);
        signals();
        dying();
        race();
        leaks();
        CHECK(!syscall(SYS_delete_module, "caprpc", O_NONBLOCK));
    }
    printf("STRESS_%s\n", failed ? "FAIL" : "PASS");
    sync();
    reboot(RB_POWER_OFF);
}
