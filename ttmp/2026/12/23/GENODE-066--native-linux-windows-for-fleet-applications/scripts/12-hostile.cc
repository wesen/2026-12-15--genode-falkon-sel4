/* An application that attacks the window program. /service is a file with its role:
 * quiet reports its input, the others misuse the messages of wire.h. */
#include "wire.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <poll.h>
#include <sys/mman.h>
using namespace Wire;
static long now() { return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
int main() {
    char role[32] {}; int f = open("/service", O_RDONLY); if (f < 0 || read(f, role, 31) <= 0) return 1;
    std::string const r(role); Message m; std::string text; int fd = -1;
    if (receive(3, m, text, &fd, 0) != Received::MESSAGE || fd < 0) return 2;
    int const w = m.v[0], h = m.v[1], serial = m.v[2];
    size_t const bytes = size_t(w) * size_t(h) * 4;
    auto *p = static_cast<unsigned *>(mmap(nullptr, bytes, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0));
    for (size_t i = 0; i < bytes / 4; ++i) p[i] = r == "quiet" ? 0xff4060c0 : 0xffc04040;
    send(3, {DAMAGE, {0, h, serial}});
    long const start = now();
    if (r == "shrink") {
        sleep(1);
        fprintf(stderr, "shrink: ftruncate to 0: %s\n", ftruncate(fd, 0) ? strerror(errno) : "SUCCEEDED");
        fprintf(stderr, "shrink: remove the seal: %s\n", fcntl(fd, F_ADD_SEALS, 0) ? strerror(errno) : "SUCCEEDED");
        for (int i = 0; i < 100; ++i) send(3, {DAMAGE, {0, h, serial}});
    }
    if (r == "bogus") {
        sleep(1);
        int const v[][3] = {{-1, h, serial}, {0, h + 1, serial}, {0, 0x7fffffff, serial}, {-0x7fffffff - 1, 0x7fffffff, serial},
                            {h, 0, serial}, {0, h, serial + 1}, {0, h, -1}, {5, 5, serial}};
        for (auto &d : v) send(3, {DAMAGE, {d[0], d[1], d[2]}});
        for (unsigned t = 0; t < 40; ++t) send(3, {t, {-1, -1, -1, -1, -1}});
        send(3, {COPY, {}}, "stolen clipboard", 16);
        send(3, {PASTE, {}});
        for (long end = now() + 1500; now() < end; ) if (receive(3, m, text, &fd, MSG_DONTWAIT) == Received::MESSAGE && m.type == PASTED)
            fprintf(stderr, "bogus: pasted without focus: [%s]\n", text.c_str());
        std::string const big(150000, 'x');
        fprintf(stderr, "bogus: sending a message that is too long\n");
        send(3, {COPY, {}}, big.data(), big.size());
    }
    if (r == "short") { sleep(1); fprintf(stderr, "short: sending 3 bytes\n"); if (write(3, "abc", 3) < 0) return 3; }
    if (r == "flood") { sleep(1); fprintf(stderr, "flood: begins\n"); while (now() < start + 6000) send(3, {DAMAGE, {0, h, serial}}); fprintf(stderr, "flood: ends\n"); }
    if (r == "deaf") pause(); /* never reads its input */
    for (;;) {
        pollfd q {3, POLLIN, 0}; poll(&q, 1, -1);
        if (receive(3, m, text, &fd, 0) != Received::MESSAGE) { fprintf(stderr, "%s: connection closed\n", role); return 0; }
        if (r == "quiet" && m.type == KEY && m.v[2] == 1) fprintf(stderr, "quiet: key %d at %ld\n", m.v[0], now() % 1000000);
        if (m.type == CLOSE) return 0;
    }
}
