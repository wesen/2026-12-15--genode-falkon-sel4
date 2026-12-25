/* Does the module gcap do what Genode needs, and does it survive mistreatment?
 * Runs as /init of a guest, never on a real machine. Mistakes with memory and locks are
 * found by the debug kernel. The numbers are only meaningful with the plain one. */
#define _GNU_SOURCE
#include "gcap.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static atomic_int *bad; /* shared by all processes */
#define CHECK(x, ...) do { int ok_ = !!(x); if (!ok_) atomic_store(bad, 1); \
    printf("GCAP %-4s ", ok_ ? "yes" : "NO"); printf(__VA_ARGS__); puts(""); } while (0)
#define MUST(x) do { if (!(x)) { atomic_store(bad, 1); printf("GCAP NO   line %d: %s, errno %d\n", __LINE__, #x, errno); _exit(1); } } while (0)
static uint64_t now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

/* --- small library, one errno or 0 for each operation --- */
static int op(int s, unsigned long o, void *a) { return ioctl(s, o, a) ? errno : 0; }
static int session(void) { int s = open("/dev/gcap", O_RDWR | O_CLOEXEC); MUST(s >= 0); return s; }
static uint32_t endpoint(int s) { uint32_t e; MUST(!op(s, GCAP_ENDPOINT, &e)); return e; }
static uint32_t object(int s, uint32_t ep, uint64_t badge)
{
    struct gcap_object o = {.endpoint = ep, .badge = badge};
    MUST(!op(s, GCAP_OBJECT, &o));
    return o.handle;
}
static uint32_t grant(int from, int to, uint32_t h)
{
    struct gcap_grant g = {.session = to, .handle = h};
    MUST(!op(from, GCAP_GRANT, &g));
    return g.there;
}
struct text { uint32_t size, caps, cap[4]; char data[GCAP_MAX_DATA]; };
static struct gcap_message sending(struct text *t)
{
    struct gcap_message m = {.data = (uintptr_t)t->data, .size = t->size, .caps = t->caps};
    memcpy(m.cap, t->cap, sizeof m.cap);
    return m;
}
static struct gcap_message receiving(struct text *t) { return (struct gcap_message){.data = (uintptr_t)t->data, .size = sizeof t->data}; }
static void received(struct text *t, struct gcap_message *m) { t->size = m->size, t->caps = m->caps, memcpy(t->cap, m->cap, sizeof t->cap); }
static __thread unsigned interruptions;
static int call(int s, uint32_t h, struct text *out, struct text *in)
{
    struct gcap_call c = {.handle = h, .out = sending(out), .in = receiving(in)};
    int e;
    while ((e = op(s, GCAP_CALL, &c)) == EINTR) interruptions++;
    if (!e) received(in, &c.in);
    return e;
}
static int serve(int s, uint32_t ep, uint32_t *token, uint64_t *badge, struct text *out, struct text *in)
{
    struct gcap_serve v = {.endpoint = ep, .wait = 1, .answer_to = *token, .out = sending(out), .in = receiving(in)};
    int e = op(s, GCAP_SERVE, &v);
    *token = v.from;
    if (!e) received(in, &v.in), *badge = v.badge;
    return e;
}
static int answer(int s, uint32_t ep, uint32_t token, struct text *out)
{
    struct gcap_serve v = {.endpoint = ep, .answer_to = token, .out = sending(out)};
    return op(s, GCAP_SERVE, &v);
}
static struct text *text(void) { struct text *t = calloc(1, sizeof *t); MUST(t); return t; }
static struct text *word(struct text *t, uint32_t x) { t->size = 4, t->caps = 0; memcpy(t->data, &x, 4); return t; }
static uint32_t value(struct text *t) { uint32_t x; memcpy(&x, t->data, 4); return x; }
static int descriptors(void)
{
    DIR *d = opendir("/proc/self/fd");
    int n = -3;
    while (readdir(d)) n++;
    closedir(d);
    return n;
}
static long slab_kb(void)
{
    char line[128];
    long kb = 0;
    FILE *f = fopen("/proc/meminfo", "r");
    while (fgets(line, sizeof line, f)) if (sscanf(line, "Slab: %ld", &kb) == 1) break;
    fclose(f);
    return kb;
}
static void finish(pid_t p) { int st; waitpid(p, &st, 0); if (st) atomic_store(bad, 1); }

/* 1. What the test of Binder asks, and the later answers that Binder does not have */
enum { OBJECTS = 10000 };
static void needs(void)
{
    int core = session(), holder = session(), other = session();
    uint32_t ep = endpoint(core), ep2 = endpoint(other);
    uint32_t first = grant(core, holder, object(core, ep, 5));
    uint32_t to_other = grant(other, holder, object(other, ep2, 77));
    struct text *out = text(), *in = text();
    pid_t owner = fork();
    if (!owner) { /* one thread. 5 hands out objects, the others say their number */
        static uint32_t own[OBJECTS];
        uint32_t token = 0;
        uint64_t badge = 0;
        close(holder), close(other);
        for (;;) {
            MUST(!serve(core, ep, &token, &badge, out, in));
            word(out, (uint32_t)badge);
            if (badge != 5) continue;
            uint32_t n = value(in);
            if (in->caps) { /* whose capability is this? */
                uint32_t k = 0;
                while (k < OBJECTS && own[k] != in->cap[0]) k++;
                word(out, k);
                continue;
            }
            if (n >= OBJECTS) { /* the session's own descriptors do not count */
                word(out, (uint32_t)descriptors());
                continue;
            }
            if (!own[n]) own[n] = object(core, ep, 1000 + n);
            out->caps = 1, out->cap[0] = own[n];
        }
    }
    static uint32_t handles[OBJECTS];
    int fds = descriptors();
    long kb = slab_kb();
    uint64_t t = now();
    for (uint32_t i = 0; i < OBJECTS; i++) {
        MUST(!call(holder, first, word(out, i), in) && in->caps == 1);
        handles[i] = in->cap[0];
    }
    t = now() - t;
    kb = slab_kb() - kb;
    CHECK(descriptors() == fds, "%d capabilities need %d more open files", OBJECTS, descriptors() - fds);
    printf("GCAP      creating and passing one takes %.1f us and %ld bytes of kernel memory\n", t / 1e3 / OBJECTS, kb * 1024 / OBJECTS);
    unsigned right = 0;
    t = now();
    for (uint32_t i = 0; i < OBJECTS; i++) right += !call(holder, handles[i], word(out, 0), in) && value(in) == 1000 + i;
    CHECK(right == OBJECTS, "the owner learns which object is called: %u of %d, %.1f us each", right, OBJECTS, (now() - t) / 1e3 / OBJECTS);
    MUST(!call(holder, first, word(out, 7), in));
    CHECK(in->cap[0] == handles[7], "the same capability has the same handle again");
    word(out, 0), out->caps = 1, out->cap[0] = handles[7];
    MUST(!call(holder, first, out, in));
    CHECK(value(in) == 7, "the owner recognizes its own object when it comes back");
    CHECK(call(holder, 200000, word(out, 0), in) == EBADF, "a guessed handle is refused");

    pid_t third = fork();
    if (!third) {
        uint32_t token = 0;
        uint64_t badge;
        close(holder), close(core);
        MUST(!serve(other, ep2, &token, &badge, out, in));
        uint32_t got = in->cap[0];
        MUST(in->caps == 4 && !in->cap[1] && badge == 77);
        int e = call(other, got, word(out, 0), in);
        CHECK(!e && value(in) == 1007, "a capability can be passed on: object 7 arrives under handle %u", got);
        answer(other, ep2, token, word(out, 1));
        _exit(0);
    }
    word(out, 0), out->caps = 4, out->cap[0] = handles[7], out->cap[1] = 0, out->cap[2] = handles[8], out->cap[3] = handles[7];
    MUST(!call(holder, to_other, out, in));
    finish(third);
    kill(owner, SIGKILL), waitpid(owner, NULL, 0);
    close(core), close(holder), close(other);
    free(out), free(in);
}

/* 2. One thread leaves 50 calls open, serves another caller and then answers backwards. */
static void later(void)
{
    enum { WAITING = 50 };
    int core = session(), users = session();
    uint32_t ep = endpoint(core);
    uint32_t wait = grant(core, users, object(core, ep, 1)), ask = grant(core, users, object(core, ep, 2));
    struct text *out = text(), *in = text();
    pid_t p[WAITING + 1];
    for (uint32_t i = 0; i <= WAITING; i++)
        if (!(p[i] = fork())) {
            close(core);
            if (i == WAITING) while (call(users, ask, word(out, 0), in) == 0 && value(in) < WAITING) usleep(1000);
            else MUST(!call(users, wait, word(out, i), in) && value(in) == i * 3);
            _exit(0);
        }
    uint32_t open[WAITING], what[WAITING], count = 0, token = 0;
    uint64_t badge;
    word(out, 0);
    for (int asked = 0; !asked;) {
        MUST(!serve(core, ep, &token, &badge, out, in));
        if (badge == 1) open[count] = token, what[count++] = value(in), token = 0;
        else asked = count == WAITING, word(out, count);
    }
    MUST(!answer(core, ep, token, out));
    unsigned good = 0, idle = 0;
    for (int i = 0; i < WAITING; i++) { /* S: sleeps without counting as load. D would count */
        char name[32], line[256] = "", *state;
        snprintf(name, sizeof name, "/proc/%d/stat", p[i]);
        FILE *f = fopen(name, "r");
        MUST(f && fgets(line, sizeof line, f) && (state = strrchr(line, ')')));
        idle += state[2] == 'S';
        fclose(f);
    }
    CHECK(idle == WAITING, "%u of %d waiting callers do not count as load", idle, WAITING);
    while (count--) good += !answer(core, ep, open[count], word(out, what[count] * 3));
    CHECK(good == WAITING, "a thread serves others while %d calls are open, and answers them in any order", WAITING);
    CHECK(answer(core, ep, open[0], out) == ESRCH, "nobody can answer twice");
    for (int i = 0; i <= WAITING; i++) finish(p[i]);
    close(core), close(users), free(out), free(in);
}

/* 3. Memory. The owner keeps no descriptor of it. */
static void memory(void)
{
    int core = session(), user = session(), before = descriptors(), ok = 1;
    enum { FILES = 2000 };
    static uint32_t h[FILES];
    for (uint32_t i = 0; i < FILES; i++) {
        struct gcap_file f = {.fd = memfd_create("page", MFD_CLOEXEC)};
        MUST(!ftruncate(f.fd, 4096) && pwrite(f.fd, &i, 4, 0) == 4 && !op(core, GCAP_FILE, &f));
        close(f.fd);
        h[i] = grant(core, user, f.handle);
    }
    CHECK(descriptors() == before, "%d pieces of memory need %d open files", FILES, descriptors() - before);
    for (uint32_t i = 0; i < FILES; i++) {
        struct gcap_file f = {.handle = h[i]};
        uint32_t x = 0;
        ok &= !op(user, GCAP_OPEN, &f) && pread(f.fd, &x, 4, 0) == 4 && x == i;
        close(f.fd);
    }
    CHECK(ok, "each one can be opened and holds its content");
    struct gcap_file f = {.handle = h[3]}, gone = {.fd = session()}, null = {.fd = open("/dev/null", O_RDWR)};
    CHECK(op(user, GCAP_REVOKE, &h[3]) == EPERM, "only the owner can take memory back");
    CHECK(op(core, GCAP_FILE, &gone) == EINVAL && op(core, GCAP_FILE, &null) == EINVAL, "a session or a device cannot become a capability");
    uint32_t own = 0;
    for (uint32_t i = 1; i <= FILES && !own; i++) if (grant(core, user, i) == h[3]) own = i;
    MUST(own && !op(core, GCAP_REVOKE, &own));
    CHECK(op(user, GCAP_OPEN, &f) == ESTALE, "after that it cannot be opened any more");
    close(gone.fd), close(null.fd), close(core), close(user);
}

/* 4. Callers of one endpoint. gcap lets them wait in order. */
static struct { atomic_ulong right, wrong; } *seen;
static void crowd(unsigned callers, unsigned servers)
{
    int core = session(), tx[8];
    uint32_t ep = endpoint(core), h[8];
    struct text *out = text(), *in = text();
    pid_t s[4], c[8];
    memset(seen, 0, sizeof *seen);
    for (unsigned i = 0; i < callers; i++) h[i] = grant(core, tx[i] = session(), object(core, ep, i));
    for (unsigned i = 0; i < servers; i++)
        if (!(s[i] = fork()))
            for (uint32_t token = 0;;) {
                uint64_t badge;
                MUST(!serve(core, ep, &token, &badge, out, in));
                word(out, value(in) * 16 + (uint32_t)badge);
            }
    uint64_t end = now() + 1000000000;
    for (unsigned i = 0; i < callers; i++)
        if (!(c[i] = fork())) {
            unsigned long right = 0, wrong = 0;
            for (uint32_t n = 0; now() < end; n = (n + 1) & 0xffffff)
                if (!call(tx[i], h[i], word(out, n), in) && value(in) == n * 16 + i) right++; else wrong++;
            atomic_fetch_add(&seen->right, right), atomic_fetch_add(&seen->wrong, wrong);
            _exit(0);
        }
    for (unsigned i = 0; i < callers; i++) finish(c[i]), close(tx[i]);
    for (unsigned i = 0; i < servers; i++) kill(s[i], SIGKILL), waitpid(s[i], NULL, 0);
    close(core), free(out), free(in);
    CHECK(seen->right && !seen->wrong, "%u callers, %u servers: %lu right and %lu wrong answers in 1 s", callers, servers, seen->right, seen->wrong);
}

/* 5. Deaths and withdrawn objects, 150 rounds of each kind. Nobody may wait for ever. */
static void deaths(void)
{
    struct text *out = text(), *in = text();
    uint64_t longest = 0;
    unsigned expected = 0, rounds = 600;
    for (unsigned i = 0; i < rounds; i++) {
        int core = session(), user = session();
        uint32_t ep = endpoint(core), own = object(core, ep, 1), h = grant(core, user, own), token = 0;
        uint64_t badge, start;
        pid_t p = fork();
        if (!p) {
            close(user);
            switch (i % 4) {
            case 0: serve(core, ep, &token, &badge, out, in); break;      /* dies with an open call */
            case 1: usleep(200); break;                                   /* dies with a queued call */
            case 2: usleep(200), op(core, GCAP_REVOKE, &own), pause(); break; /* queued */
            case 3: serve(core, ep, &token, &badge, out, in);             /* an accepted call may finish */
                op(core, GCAP_REVOKE, &own), answer(core, ep, token, word(out, 9)), pause();
            }
            _exit(0);
        }
        close(core);
        start = now();
        int e = call(user, h, word(out, 1), in);
        uint64_t took = now() - start;
        if (took > longest) longest = took;
        expected += i % 4 == 0 ? e == EPIPE : i % 4 == 3 ? !e && value(in) == 9 : e == ESTALE;
        if (i % 4 == 3) MUST(call(user, h, word(out, 1), in) == ESTALE);
        kill(p, SIGKILL), waitpid(p, NULL, 0), close(user);
    }
    CHECK(expected == rounds && longest < 2000000000ull, "%u of %u calls end properly when the server dies or withdraws, after at most %.1f ms", expected, rounds, longest / 1e6);

    /* the caller dies instead, before and after the server has taken its call */
    int core = session(), user = session();
    uint32_t ep = endpoint(core), h = grant(core, user, object(core, ep, 1)), token = 0;
    uint64_t badge;
    unsigned good = 0;
    for (unsigned i = 0; i < 200; i++) {
        pid_t p = fork();
        if (!p) { call(user, h, word(out, i), in); _exit(0); }
        if (i % 2) usleep(200), kill(p, SIGKILL), waitpid(p, NULL, 0), good++;
        else {
            token = 0;
            MUST(!serve(core, ep, &token, &badge, word(out, 0), in));
            kill(p, SIGKILL), waitpid(p, NULL, 0);
            good += !answer(core, ep, token, word(out, 0)); /* nobody is there, and that is no error */
        }
    }
    CHECK(good == 200, "%u of 200 dead callers leave the server in order", good);
    close(core), close(user), free(out), free(in);
}

/* 6. Arguments without sense, and every size of message */
static void nonsense(void)
{
    int core = session(), user = session();
    uint32_t ep = endpoint(core), h = grant(core, user, object(core, ep, 1)), token = 0;
    struct text *out = text(), *in = text();
    char *page = mmap(NULL, 8192, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    munmap(page + 4096, 4096);
    int ok = 1;
    unsigned long const all[] = {GCAP_ENDPOINT, GCAP_OBJECT, GCAP_CALL, GCAP_SERVE, GCAP_DROP, GCAP_REVOKE, GCAP_FILE, GCAP_OPEN, GCAP_GRANT};
    for (unsigned i = 0; i < sizeof all / sizeof all[0]; i++) ok &= op(user, all[i], NULL) == EFAULT && op(user, all[i], page + 4094) == EFAULT;
    ok &= op(user, _IO(0xc8, 99), NULL) == ENOTTY;
    struct gcap_call big = {.handle = h, .out.size = GCAP_MAX_DATA + 1}, many = {.handle = h, .out.caps = 5};
    struct gcap_call where = {.handle = h, .out = {.size = 100, .data = (uintptr_t)page + 4000}};
    struct gcap_call unknown = {.handle = h, .out = {.caps = 1, .cap = {4711}}};
    ok &= op(user, GCAP_CALL, &big) == EMSGSIZE && op(user, GCAP_CALL, &many) == EMSGSIZE;
    ok &= op(user, GCAP_CALL, &where) == EFAULT && op(user, GCAP_CALL, &unknown) == EBADF;
    struct gcap_grant null = {.session = open("/dev/null", O_RDWR), .handle = h};
    ok &= op(user, GCAP_GRANT, &null) == EBADF;
    struct gcap_drop none = {.handle = h};
    ok &= op(user, GCAP_DROP, &none) == EINVAL;
    CHECK(ok, "arguments without sense are refused");
    pid_t p = fork();
    if (!p) {
        uint64_t badge;
        close(user);
        for (;;) { /* give the text back, in reverse */
            MUST(!serve(core, ep, &token, &badge, out, in));
            out->size = in->size;
            for (uint32_t i = 0; i < in->size; i++) out->data[i] = in->data[in->size - 1 - i];
        }
    }
    unsigned sizes[] = {0, 1, 511, 512, 513, 4095, 4096, 4097, 8191, 8192};
    for (unsigned k = 0; k < 10; k++) {
        out->size = sizes[k];
        for (uint32_t i = 0; i < out->size; i++) out->data[i] = (char)(i * 7 + k);
        ok &= !call(user, h, out, in) && in->size == sizes[k];
        for (uint32_t i = 0; i < in->size; i++) ok &= in->data[i] == out->data[in->size - 1 - i];
    }
    CHECK(ok, "messages of 0 to %d bytes arrive complete", GCAP_MAX_DATA);
    struct gcap_call small = {.handle = h, .out = {.size = 100, .data = (uintptr_t)out->data}, .in = {.size = 99, .data = (uintptr_t)in->data}};
    CHECK(op(user, GCAP_CALL, &small) == EMSGSIZE && !call(user, h, word(out, 1), in), "an answer that does not fit is an error of this call only");
    kill(p, SIGKILL), waitpid(p, NULL, 0);
    close(core), close(user), close(null.session), free(out), free(in);
}

/* 7. Signals. Genode ends a thread by a signal whose handler leaves. The same thread may also
 * just handle a signal and go on waiting. */
static void leave(int n) { (void)n; syscall(SYS_exit, 0); }
static void nothing(int n) { (void)n; }
static int sig_user, sig_foreign;
static uint32_t sig_handle;
static atomic_int sig_tid, sig_pending;
static void *ended(void *arg)
{
    struct text *t = text();
    atomic_store(&sig_tid, (int)syscall(SYS_gettid));
    call(sig_user, sig_handle, word(t, 1), t); /* nobody answers */
    return arg;
}
static void *foreign(void *arg)
{
    struct text *t = text();
    while (!atomic_load(&sig_pending)) usleep(100);
    struct gcap_call c = {.handle = sig_handle, .pending = (uint32_t)atomic_load(&sig_pending), .in = receiving(t)};
    sig_foreign = op(sig_user, GCAP_CALL, &c);
    atomic_store(&sig_pending, 0);
    free(t);
    return arg;
}
static void *continued(void *arg)
{
    struct text *t = text(), *u = text();
    struct gcap_call c = {.handle = sig_handle, .out = sending(word(t, 20)), .in = receiving(u)};
    atomic_store(&sig_tid, (int)syscall(SYS_gettid));
    MUST(op(sig_user, GCAP_CALL, &c) == EINTR && c.pending);
    atomic_store(&sig_pending, (int)c.pending);
    while (atomic_load(&sig_pending)) usleep(100);
    int e;
    while ((e = op(sig_user, GCAP_CALL, &c)) == EINTR);
    *(int *)arg = !e && value(u) == 21 && !c.pending;
    free(t), free(u);
    return NULL;
}
static int waits(int tid)
{
    char name[64], line[256] = "", *state;
    snprintf(name, sizeof name, "/proc/self/task/%d/stat", tid);
    FILE *f = fopen(name, "r");
    if (!f) return 0;
    state = fgets(line, sizeof line, f) ? strrchr(line, ')') : NULL;
    fclose(f);
    return state && (state[2] == 'S' || state[2] == 'D' || state[2] == 'I');
}
static void signals(void)
{
    pid_t p = fork(); /* the old module does not let such a process end properly */
    if (!p) {
        enum { THREADS = 100 };
        int core = session(), good = 0, gone = 0;
        uint32_t ep = endpoint(core), token = 0;
        uint64_t badge;
        struct text *out = text(), *in = text();
        pthread_t t, u;
        sig_user = session();
        sig_handle = grant(core, sig_user, object(core, ep, 1));
        sigaction(SIGUSR1, &(struct sigaction){.sa_handler = leave}, NULL);
        sigaction(SIGUSR2, &(struct sigaction){.sa_handler = nothing}, NULL);
        for (int i = 0; i < THREADS; i++) {
            int tid;
            atomic_store(&sig_tid, 0);
            pthread_create(&t, NULL, ended, NULL);
            while (!(tid = atomic_load(&sig_tid)) || !waits(tid)) usleep(50);
            token = 0;
            if (i % 2) MUST(!serve(core, ep, &token, &badge, out, in)); /* every other call is accepted */
            uint64_t end = now() + 1000000000;
            while (!syscall(SYS_tgkill, getpid(), tid, SIGUSR1) && now() < end) usleep(5);
            gone += now() < end;
            if (now() >= end) break;
            if (token) good += !answer(core, ep, token, word(out, 1));
        }
        CHECK(gone == THREADS, "%d of %d threads that wait in a call can be ended by a signal", gone, THREADS);
        CHECK(good == THREADS / 2, "their calls can still be answered");
        if (gone == THREADS) {
            int right = 0;
            atomic_store(&sig_tid, 0);
            pthread_create(&t, NULL, continued, &right);
            pthread_create(&u, NULL, foreign, NULL);
            token = 0;
            do MUST(!serve(core, ep, &token, &badge, out, in)); /* also requests of ended threads */
            while (value(in) != 20);
            while (!atomic_load(&sig_pending) && !waits(atomic_load(&sig_tid))) usleep(50);
            pthread_kill(t, SIGUSR2);
            pthread_join(u, NULL);
            CHECK(sig_foreign == ESRCH, "another thread cannot continue a call");
            MUST(!answer(core, ep, token, word(out, 21)));
            pthread_join(t, NULL);
            CHECK(right, "the thread itself can, and gets the answer");
            /* Nothing interrupts a call after this one, so only the end of the session frees it. */
            int tid;
            atomic_store(&sig_tid, 0);
            pthread_create(&t, NULL, ended, NULL);
            while (!(tid = atomic_load(&sig_tid)) || !waits(tid)) usleep(50);
            while (!syscall(SYS_tgkill, getpid(), tid, SIGUSR1)) usleep(5);
        }
        fflush(stdout);
        kill(getpid(), SIGKILL);
    }
    waitpid(p, NULL, 0);

    /* one signal every 150 us, while calls take about 300 us */
    enum { CALLS = 1500 };
    int core = session(), user = session();
    uint32_t ep = endpoint(core), h = grant(core, user, object(core, ep, 1));
    struct text *out = text(), *in = text();
    pid_t server = fork();
    if (!server) {
        uint32_t token = 0, next = 0;
        uint64_t badge;
        close(user);
        for (;;) {
            MUST(!serve(core, ep, &token, &badge, out, in));
            MUST(value(in) == next); /* each request once and in order */
            for (uint64_t end = now() + 250000; now() < end;);
            word(out, next++ * 2);
        }
    }
    sigaction(SIGALRM, &(struct sigaction){.sa_handler = nothing}, NULL);
    setitimer(ITIMER_REAL, &(struct itimerval){{0, 150}, {0, 150}}, NULL);
    unsigned right = 0;
    interruptions = 0;
    for (uint32_t i = 0; i < CALLS; i++) right += !call(user, h, word(out, i), in) && value(in) == i * 2;
    setitimer(ITIMER_REAL, &(struct itimerval){0}, NULL);
    CHECK(right == CALLS && interruptions > CALLS / 4, "%u of %d calls arrive once in spite of %u interruptions", right, CALLS, interruptions);
    kill(server, SIGKILL), waitpid(server, NULL, 0);
    close(core), close(user), free(out), free(in);
}

/* 8. Everything at once on the same two sessions */
static atomic_int stop;
static pthread_t racers[18];
static int race_core, race_user;
static uint32_t race_ep;
static _Atomic uint32_t own[32], held[32];
static void *racer(void *arg)
{
    unsigned k = (unsigned)(uintptr_t)arg, n = k;
    struct text *out = text(), *in = text();
    uint32_t token = 0;
    uint64_t badge;
    while (!atomic_load(&stop)) {
        unsigned i = (n = n * 1103515245 + 12345) / 65536 % 32;
        uint32_t h = own[i], u = held[i];
        switch (k % 6) {
        case 0: { /* new object, the old one is withdrawn */
            struct gcap_object o = {.endpoint = race_ep, .badge = i};
            struct gcap_grant g = {.session = race_user};
            struct gcap_drop d = {.handle = h, .count = 1};
            if (op(race_core, GCAP_OBJECT, &o)) break;
            g.handle = o.handle;
            if (!op(race_core, GCAP_GRANT, &g)) held[i] = g.there;
            own[i] = o.handle;
            op(race_core, GCAP_REVOKE, &h), op(race_core, GCAP_DROP, &d);
            break;
        }
        case 1: { /* and disturb somebody who may be waiting */
            struct gcap_drop d = {.handle = u, .count = 1 + n % 3};
            op(race_user, GCAP_DROP, &d);
            if (racers[n % 18]) pthread_kill(racers[n % 18], SIGUSR2);
            break;
        }
        case 2: case 3:
            word(out, n), out->size = 4 + n % 900, out->caps = 2, out->cap[0] = u, out->cap[1] = held[(i + 1) % 32];
            call(race_user, u, out, in);
            break;
        default: { /* wait = 0 would never take a call, so the main thread keeps calls coming */
            serve(race_core, race_ep, &token, &badge, out, in);
            word(out, 1);
            if (in->caps) { out->caps = 1, out->cap[0] = in->cap[0]; }
        }
        }
    }
    free(out), free(in);
    return NULL;
}
static void race(void)
{
    enum { THREADS = 18 };
    sigaction(SIGUSR2, &(struct sigaction){.sa_handler = nothing}, NULL);
    race_core = session(), race_user = session(), race_ep = endpoint(race_core);
    pid_t p = fork(); /* in a process of its own: the threads that still wait end with it */
    if (!p) {
        for (uintptr_t i = 0; i < THREADS; i++) pthread_create(&racers[i], NULL, racer, (void *)i);
        sleep(4);
        _exit(0); /* in the middle of everything */
    }
    finish(p);
    close(race_core), close(race_user);
    puts("GCAP      4 s of everything at once are over");
}
static void leaks(void)
{
    mount("debugfs", "/sys/kernel/debug", "debugfs", 0, NULL);
    int f = open("/sys/kernel/debug/kmemleak", O_RDWR);
    if (f < 0) return;
    for (int i = 0; i < 2; i++) { sleep(6); MUST(write(f, "scan", 4) == 4); }
    static char t[65536];
    ssize_t n = read(f, t, sizeof t - 1);
    t[n > 0 ? n : 0] = 0;
    CHECK(!strstr(t, "gcap"), "no memory is lost");
    if (strstr(t, "gcap")) puts(t);
}

int main(void)
{
    if (getpid() != 1) return puts("only as /init of a guest"), 2;
    setvbuf(stdout, NULL, _IOLBF, 0);
    mount("proc", "/proc", "proc", 0, NULL);
    mount("sysfs", "/sys", "sysfs", 0, NULL);
    mount("devtmpfs", "/dev", "devtmpfs", 0, NULL);
    bad = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    seen = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    int module = open("/kmod/gcap.ko", O_RDONLY | O_CLOEXEC);
    char options[32] = "", *how = getenv("HANDOVER"); /* from the command line of the kernel */
    if (how) snprintf(options, sizeof options, "handover=%s", how);
    int e = syscall(SYS_finit_module, module, options, 0) ? errno : 0;
    CHECK(!e, "the module loads%s%s", how ? " with " : "", options);
    if (!e) {
        needs(), later(), memory(), nonsense();
        crowd(1, 1), crowd(6, 1), crowd(6, 3);
        deaths(), signals(), race(), leaks();
        CHECK(!syscall(SYS_delete_module, "gcap", O_NONBLOCK), "the module unloads, so nothing refers to it any more");
    }
    printf("GCAP_%s\n", *bad ? "FAIL" : "PASS");
    sync();
    reboot(RB_POWER_OFF);
}
