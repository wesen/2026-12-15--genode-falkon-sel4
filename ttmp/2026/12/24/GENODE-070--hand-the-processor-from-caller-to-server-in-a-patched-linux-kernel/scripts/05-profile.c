/* Where does the time of a call go? Samples the instruction pointer of one processor while a
 * caller and its server call each other there. Runs as /init of a guest. */
#define _GNU_SOURCE
#include "gcap.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/perf_event.h>
#include <sched.h>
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
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define DO(x) ({ long r_ = (long)(x); if (r_ < 0) { printf("line %d: %s: %s\n", __LINE__, #x, strerror(errno)); fflush(stdout); reboot(RB_POWER_OFF); } r_; })
enum { PAGES = 1024, SYMBOLS = 300000 };
static struct symbol { uint64_t at; unsigned hits; char name[52]; } *symbol;
static unsigned symbols;
static uint64_t now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static void pin(int cpu)
{
    cpu_set_t set;
    CPU_ZERO(&set); CPU_SET(cpu, &set);
    DO(sched_setaffinity(0, sizeof set, &set));
}
static int by_address(void const *a, void const *b)
{
    uint64_t x = ((struct symbol const *)a)->at, y = ((struct symbol const *)b)->at;
    return (x > y) - (x < y);
}
static int by_hits(void const *a, void const *b) { return (int)((struct symbol const *)b)->hits - (int)((struct symbol const *)a)->hits; }

int main(void)
{
    if (getpid() != 1) return puts("only as /init of a guest"), 2;
    setvbuf(stdout, NULL, _IOLBF, 0);
    mount("proc", "/proc", "proc", 0, NULL);
    mount("sysfs", "/sys", "sysfs", 0, NULL);
    mount("devtmpfs", "/dev", "devtmpfs", 0, NULL);
    DO(syscall(SYS_finit_module, DO(open("/kmod/gcap.ko", O_RDONLY | O_CLOEXEC)), "", 0));
    int k = DO(open("/proc/sys/kernel/kptr_restrict", O_WRONLY));
    DO(write(k, "0", 1)), close(k);
    symbol = calloc(SYMBOLS, sizeof *symbol);
    FILE *f = fopen("/proc/kallsyms", "r");
    char line[512], type;
    while (symbols < SYMBOLS && fgets(line, sizeof line, f)) {
        unsigned long long at;
        if (sscanf(line, "%llx %c %51s", &at, &type, symbol[symbols].name) == 3 && strchr("tTwW", type)) symbol[symbols++].at = at;
    }
    qsort(symbol, symbols, sizeof *symbol, by_address);

    int core = DO(open("/dev/gcap", O_RDWR)), user = DO(open("/dev/gcap", O_RDWR));
    uint32_t ep;
    DO(ioctl(core, GCAP_ENDPOINT, &ep));
    struct gcap_object o = {.endpoint = ep};
    DO(ioctl(core, GCAP_OBJECT, &o));
    struct gcap_grant g = {.session = user, .handle = o.handle};
    DO(ioctl(core, GCAP_GRANT, &g));
    pid_t server = fork();
    if (!server) {
        uint32_t word = 0;
        pin(1);
        for (struct gcap_serve v = {.endpoint = ep, .wait = 1};; v.answer_to = v.from) {
            v.out = v.in = (struct gcap_message){.data = (uintptr_t)&word, .size = 4};
            DO(ioctl(core, GCAP_SERVE, &v));
        }
    }
    _Atomic uint64_t *count = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    pid_t client = fork();
    if (!client) {
        pin(1);
        for (uint32_t word = 0;; (*count)++) {
            struct gcap_call c = {.handle = g.there, .out = {.data = (uintptr_t)&word, .size = 4}, .in = {.data = (uintptr_t)&word, .size = 4}};
            DO(ioctl(user, GCAP_CALL, &c));
        }
    }
    pin(0);
    usleep(200000);
    struct perf_event_attr a = {.type = PERF_TYPE_HARDWARE, .size = sizeof a, .config = PERF_COUNT_HW_CPU_CYCLES,
                                .sample_period = 100003, .sample_type = PERF_SAMPLE_IP};
    int fd = (int)syscall(SYS_perf_event_open, &a, -1, 1, -1, 0);
    if (fd < 0) { /* no counter in this guest. The timer does not see code that blocks interrupts */
        puts("PROFILE by timer");
        a.type = PERF_TYPE_SOFTWARE, a.config = PERF_COUNT_SW_CPU_CLOCK;
        fd = (int)DO(syscall(SYS_perf_event_open, &a, -1, 1, -1, 0));
    }
    struct perf_event_mmap_page *ring = mmap(NULL, (PAGES + 1) * 4096, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (ring == MAP_FAILED) DO(-1);
    char *data = (char *)ring + 4096;
    unsigned total = 0, in_user = 0;
    uint64_t start = now(), first = *count, tail = 0;
    while (now() < start + 4000000000ull) {
        uint64_t head = __atomic_load_n(&ring->data_head, __ATOMIC_ACQUIRE);
        while (tail < head) {
            struct perf_event_header *h = (void *)(data + tail % (PAGES * 4096));
            if (h->type == PERF_RECORD_SAMPLE) {
                uint64_t ip = *(uint64_t *)(data + (tail + 8) % (PAGES * 4096));
                total++;
                if (ip < 1ull << 63) in_user++;
                else {
                    unsigned lo = 0, hi = symbols;
                    while (hi - lo > 1) { unsigned m = (lo + hi) / 2; if (symbol[m].at <= ip) lo = m; else hi = m; }
                    symbol[lo].hits++;
                }
            }
            tail += h->size;
        }
        __atomic_store_n(&ring->data_tail, tail, __ATOMIC_RELEASE);
        usleep(2000);
    }
    double ns = (double)(now() - start) / (double)(*count - first);
    kill(client, SIGKILL), kill(server, SIGKILL);
    printf("PROFILE %.0f ns for each call, %u samples\n", ns, total);
    printf("PROFILE %6.1f ns %5.1f %%  user\n", ns * in_user / total, 100.0 * in_user / total);
    qsort(symbol, symbols, sizeof *symbol, by_hits);
    for (unsigned i = 0; i < 90 && symbol[i].hits; i++)
        printf("PROFILE %6.1f ns %5.1f %%  %s\n", ns * symbol[i].hits / total, 100.0 * symbol[i].hits / total, symbol[i].name);
    puts("PROFILE_PASS");
    sync();
    reboot(RB_POWER_OFF);
}
