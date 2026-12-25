/* Can Binder carry the capabilities of Genode? Runs as /init of a guest.
 *
 * core    owns 10,000 objects. It is what Binder calls the context manager, handle 0.
 * holder  asks core for all of them, calls each one and passes one on to another process.
 * other   gets this one from holder, not from core, and calls it. */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/android/binder.h>
#include <linux/android/binderfs.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define DO(x) ({ long r_ = (long)(x); if (r_ < 0) { printf("line %d: %s: %s\n", __LINE__, #x, strerror(errno)); _exit(1); } r_; })
enum { OBJECTS = 10000, FIRST = 1000 };
/* what a caller can ask for */
enum { GET, WHO, IS_YOURS, OFFER, TAKE, TWO };

static int fd;
struct request { uint32_t n; };
struct packet {
    struct request q;
    uint32_t space;
    struct flat_binder_object cap;
};
struct got { uint32_t code, n; int has_cap, own; uint64_t cap, target; binder_uintptr_t buffer; };

static uint64_t now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static void start(void)
{
    DO(fd = open("/dev/binderfs/binder", O_RDWR | O_CLOEXEC));
    if (mmap(NULL, 1 << 20, PROT_READ, MAP_PRIVATE | MAP_NORESERVE, fd, 0) == MAP_FAILED) DO(-1);
}
static void give(void const *data, size_t size)
{
    struct binder_write_read b = {.write_buffer = (uintptr_t)data, .write_size = size};
    DO(ioctl(fd, BINDER_WRITE_READ, &b));
}
static void command(uint32_t c, void const *data, size_t size)
{
    char w[32];
    memcpy(w, &c, 4), memcpy(w + 4, data, size);
    give(w, 4 + size);
}
/* cap: 0 none, 1 own object with the number v, 2 handle v */
static void put(uint32_t command_, uint32_t to, uint32_t code, uint32_t n, int cap, uint64_t v)
{
    static struct packet p;
    static binder_size_t offset = offsetof(struct packet, cap);
    p = (struct packet){.q.n = n};
    if (cap == 1) p.cap = (struct flat_binder_object){.hdr.type = BINDER_TYPE_BINDER, .binder = v, .cookie = v};
    if (cap == 2) p.cap = (struct flat_binder_object){.hdr.type = BINDER_TYPE_HANDLE, .handle = (uint32_t)v};
    struct binder_transaction_data t = {.target.handle = to, .code = code, .data_size = cap ? sizeof p : sizeof p.q,
        .data.ptr.buffer = (uintptr_t)&p, .offsets_size = cap ? sizeof offset : 0, .data.ptr.offsets = (uintptr_t)&offset};
    char w[4 + sizeof t];
    memcpy(w, &command_, 4), memcpy(w + 4, &t, sizeof t);
    give(w, sizeof w);
}
static struct got take(uint32_t until)
{
    static char r[4096];
    static uint32_t left, at;
    for (;;) {
        if (at >= left) {
            struct binder_write_read b = {.read_buffer = (uintptr_t)r, .read_size = sizeof r};
            DO(ioctl(fd, BINDER_WRITE_READ, &b));
            left = (uint32_t)b.read_consumed, at = 0;
        }
        uint32_t c;
        memcpy(&c, r + at, 4);
        char *body = r + at + 4;
        at += 4 + _IOC_SIZE(c);
        struct binder_ptr_cookie k;
        switch (c) {
        case BR_NOOP: case BR_TRANSACTION_COMPLETE: case BR_SPAWN_LOOPER: case BR_RELEASE: case BR_DECREFS: break;
        case BR_INCREFS: memcpy(&k, body, sizeof k); command(BC_INCREFS_DONE, &k, sizeof k); break;
        case BR_ACQUIRE: memcpy(&k, body, sizeof k); command(BC_ACQUIRE_DONE, &k, sizeof k); break;
        case BR_TRANSACTION: case BR_REPLY: {
            struct binder_transaction_data t;
            memcpy(&t, body, sizeof t);
            struct packet const *p = (void const *)(uintptr_t)t.data.ptr.buffer;
            struct got g = {.code = t.code, .n = p->q.n, .target = t.target.ptr, .buffer = t.data.ptr.buffer};
            if (t.offsets_size) {
                g.has_cap = 1, g.own = p->cap.hdr.type == BINDER_TYPE_BINDER;
                g.cap = g.own ? p->cap.binder : p->cap.handle;
            }
            if (c != until) printf("unexpected message\n"), _exit(1);
            return g;
        }
        default: printf("Binder says %#x (%u)\n", c, _IOC_NR(c)); _exit(1);
        }
    }
}
static void done(struct got *g) { command(BC_FREE_BUFFER, &g->buffer, sizeof g->buffer); }
/* A handle disappears with its message unless it is acquired first. */
static void keep(uint64_t handle) { uint32_t h = (uint32_t)handle; command(BC_ACQUIRE, &h, 4); }
static struct got call(uint32_t to, uint32_t code, uint32_t n, int cap, uint64_t v)
{
    put(BC_TRANSACTION, to, code, n, cap, v);
    struct got g = take(BR_REPLY);
    if (g.has_cap && !g.own) keep(g.cap);
    done(&g);
    return g;
}

static void core(int ready)
{
    uint64_t offered = 0;
    start();
    DO(ioctl(fd, BINDER_SET_CONTEXT_MGR, 0));
    uint32_t enter = BC_ENTER_LOOPER;
    give(&enter, 4);
    DO(write(ready, "", 1));
    for (;;) {
        struct got g = take(BR_TRANSACTION);
        if (g.has_cap && !g.own) keep(g.cap), offered = g.cap;
        uint64_t target = g.target;
        struct got q = g;
        done(&g);
        switch (q.code) {
        case GET: put(BC_REPLY, 0, 0, 0, 1, FIRST + q.n); break;
        case WHO: put(BC_REPLY, 0, 0, (uint32_t)target, 0, 0); break;     /* the kernel says which object */
        case IS_YOURS: put(BC_REPLY, 0, 0, q.own ? (uint32_t)q.cap : 0, 0, 0); break;
        case OFFER: put(BC_REPLY, 0, 0, 0, 0, 0); break;
        case TAKE: put(BC_REPLY, 0, 0, 0, offered ? 2 : 0, offered); break;
        }
    }
}
static int descriptors(pid_t p)
{
    char path[64];
    snprintf(path, sizeof path, "/proc/%d/fd", p);
    DIR *d = opendir(path);
    int n = -2;
    while (d && readdir(d)) n++;
    if (d) closedir(d);
    return n;
}
static long free_kb(void)
{
    char line[128];
    long kb = 0;
    FILE *f = fopen("/proc/meminfo", "r");
    while (fgets(line, sizeof line, f)) if (sscanf(line, "Slab: %ld", &kb) == 1) break;
    fclose(f);
    return kb;
}
#define SHOW_(f, ok, ...) (printf("BINDER %-5s ", (ok) ? "yes" : "NO"), printf(__VA_ARGS__), puts(""), f |= !(ok))
#define SHOW(...) SHOW_(failed, __VA_ARGS__)

/* Genode's core leaves calls open and answers them later, while the same thread serves
 * others. One thread owns the objects here, and two callers want something. */
static void later(int *failed)
{
    int ready[2];
    char c;
    DO(pipe(ready));
    pid_t caller[2];
    for (int i = 0; i < 2; i++) {
        if (!(caller[i] = DO(fork()))) {
            DO(read(ready[0], &c, 1));
            start();
            usleep(50000 * (unsigned)i);
            call(0, WHO, (uint32_t)i, 0, 0);
            _exit(0);
        }
    }
    start();
    DO(ioctl(fd, BINDER_SET_CONTEXT_MGR, 0));
    uint32_t enter = BC_ENTER_LOOPER;
    give(&enter, 4);
    DO(write(ready[1], "12", 2));
    struct got first = take(BR_TRANSACTION);
    DO(fcntl(fd, F_SETFL, O_NONBLOCK));
    int second = 0;
    uint64_t end = now() + 500000000;
    while (now() < end && !second) {
        char r[256];
        struct binder_write_read b = {.read_buffer = (uintptr_t)r, .read_size = sizeof r};
        if (!ioctl(fd, BINDER_WRITE_READ, &b))
            for (uint32_t at = 0, k; at < b.read_consumed; at += 4 + _IOC_SIZE(k)) memcpy(&k, r + at, 4), second |= k == BR_TRANSACTION;
        usleep(1000);
    }
    DO(fcntl(fd, F_SETFL, 0));
    done(&first);
    SHOW_(*failed, second, "a thread gets the next call while an earlier one is still unanswered");
    for (int i = 0; i < 2; i++) kill(caller[i], SIGKILL), waitpid(caller[i], NULL, 0);
}

int main(void)
{
    if (getpid() != 1) return puts("only as /init of a guest"), 2;
    setvbuf(stdout, NULL, _IOLBF, 0);
    mount("proc", "/proc", "proc", 0, NULL);
    mount("devtmpfs", "/dev", "devtmpfs", 0, NULL);
    mkdir("/dev/binderfs", 0755);
    DO(mount("binder", "/dev/binderfs", "binder", 0, NULL));
    struct binderfs_device device = {.name = "binder"};
    if (ioctl(DO(open("/dev/binderfs/binder-control", O_RDONLY | O_CLOEXEC)), BINDER_CTL_ADD, &device) && errno != EEXIST) DO(-1);
    int ready[2], failed = 0, status;
    char c;
    DO(pipe(ready));
    pid_t owner = DO(fork());
    if (!owner) core(ready[1]);
    DO(read(ready[0], &c, 1));

    pid_t other = DO(fork());
    if (!other) { /* offers an object of its own, then waits for a capability */
        start();
        call(0, OFFER, 0, 1, 77);
        DO(write(ready[1], "", 1));
        struct got g = take(BR_TRANSACTION);
        keep(g.cap);
        uint64_t handle = g.cap;
        int valid = g.has_cap && !g.own && g.target == 77;
        done(&g);
        put(BC_REPLY, 0, 0, 0, 0, 0);
        struct got a = call((uint32_t)handle, WHO, 0, 0, 0);
        SHOW(valid && a.n == FIRST + 7, "a capability can be passed on: object %u arrives under handle %lu", a.n - FIRST, handle);
        _exit(failed);
    }
    DO(read(ready[0], &c, 1));

    pid_t holder = DO(fork());
    if (!holder) {
        static uint32_t handles[OBJECTS];
        start();
        uint32_t to_other = (uint32_t)call(0, TAKE, 0, 0, 0).cap;
        long before = free_kb();
        uint64_t t = now();
        for (uint32_t i = 0; i < OBJECTS; i++) handles[i] = (uint32_t)call(0, GET, i, 0, 0).cap;
        t = now() - t;
        long after = free_kb();
        SHOW(descriptors(getpid()) < 10 && descriptors(owner) < 10, "%d capabilities need %d open files in the holder and %d in the owner",
             OBJECTS, descriptors(getpid()), descriptors(owner));
        printf("BINDER       creating and passing one takes %.1f us and %ld bytes of kernel memory\n", t / 1e3 / OBJECTS, (after - before) * 1024 / OBJECTS);
        unsigned right = 0;
        t = now();
        for (uint32_t i = 0; i < OBJECTS; i++) right += call(handles[i], WHO, 0, 0, 0).n == FIRST + i;
        SHOW(right == OBJECTS, "the owner learns from the kernel which object is called: %u of %d, %.1f us each", right, OBJECTS, (now() - t) / 1e3 / OBJECTS);
        SHOW(call(0, GET, 7, 0, 0).cap == handles[7], "the same capability has the same handle again");
        SHOW(call(0, IS_YOURS, 0, 2, handles[7]).n == FIRST + 7, "the owner recognizes its own object when it comes back");
        call(to_other, TWO, 0, 2, handles[7]);
        put(BC_TRANSACTION, 60000, WHO, 0, 0, 0); /* a guessed handle */
        struct binder_write_read b = {0};
        char r[256];
        uint32_t answer = 0;
        for (int i = 0; i < 4 && answer != BR_FAILED_REPLY; i++) {
            b = (struct binder_write_read){.read_buffer = (uintptr_t)r, .read_size = sizeof r};
            DO(ioctl(fd, BINDER_WRITE_READ, &b));
            for (uint32_t at = 0; at < b.read_consumed; at += 4 + _IOC_SIZE(answer)) memcpy(&answer, r + at, 4);
        }
        SHOW(answer == BR_FAILED_REPLY, "a guessed handle is refused");
        _exit(failed);
    }
    waitpid(holder, &status, 0), failed |= status;
    waitpid(other, &status, 0), failed |= status;
    kill(owner, SIGKILL), waitpid(owner, NULL, 0);
    later(&failed);
    printf("BINDER_%s\n", failed ? "FAIL" : "PASS");
    sync();
    reboot(RB_POWER_OFF);
}
