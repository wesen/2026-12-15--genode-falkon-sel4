/* Stands in for Blink to test the window program: draws a pattern in the size
 * of the window, prints its input and tries what the sandbox must refuse. */
#include "../renderer/document.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dirent.h>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <string>
#include <unistd.h>
static int w, h, px = 50, py = 50;
static Blink_callbacks cb;
extern "C" {
int blink_start(const Blink_callbacks *c, const char *, size_t n, const char *, const Blink_packs *, int a, int b) {
    cb = *c; w = a; h = b;
    fprintf(stderr, "STUB html=%zu\n", n);
    int entries = 0;
    if (DIR *d = opendir("/")) { while (auto *e = readdir(d)) if (e->d_name[0] != '.') { fprintf(stderr, "STUB / has %s\n", e->d_name); } closedir(d); }
    if (DIR *d = opendir("/proc")) { while (auto *e = readdir(d)) entries += e->d_name[0] >= '1' && e->d_name[0] <= '9'; closedir(d); }
    int s = socket(AF_INET, SOCK_STREAM, 0);
    sockaddr_in a4 {}; a4.sin_family = AF_INET; a4.sin_port = htons(22); a4.sin_addr.s_addr = htonl(0x7f000001);
    bool const net = s >= 0 && !connect(s, reinterpret_cast<sockaddr *>(&a4), sizeof(a4));
    fprintf(stderr, "STUB processes=%d network=%d display=%s home=%d write_app=%d\n", entries, net,
            getenv("DISPLAY") ? "yes" : "no", !access("/home", F_OK), !access("/app", W_OK));
    cb.request(cb.user, "{\"op\":\"view\"}", 13);
    return 1;
}
void blink_pump() { }
int blink_animation_due() { return 0; }
int blink_paint(const Blink_raster *r) {
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        auto *p = reinterpret_cast<unsigned *>(static_cast<char *>(r->pixels) + size_t(y) * r->stride_bytes) + x;
        bool const edge = !x || !y || x == w - 1 || y == h - 1, dot = abs(x - px) < 8 && abs(y - py) < 8;
        *p = dot ? 0xffe0218a : edge ? 0xff000000 : (x / 32 + y / 32) & 1 ? 0xffeeeef8 : 0xffffffff;
    }
    return 1;
}
void blink_resize(int a, int b) { w = a; h = b; }
void blink_motion(int x, int y, unsigned) { px = x; py = y; }
void blink_button(int x, int y, int b, int p, unsigned m) { fprintf(stderr, "STUB button %d,%d b=%d press=%d mod=%u\n", x, y, b, p, m); }
void blink_wheel(int, int, int r, int u, unsigned m) { fprintf(stderr, "STUB wheel right=%d up=%d mod=%u\n", r, u, m); }
void blink_key(unsigned c, unsigned k, int a, unsigned m) {
    fprintf(stderr, "STUB key U+%04X code=%u action=%d mod=%u\n", c, k, a, m);
    if (a == BLINK_PRESS && m == BLINK_CONTROL && c == 'c') cb.copy(cb.user, "gr\xc3\xbc\xc3\x9f", 7);
    if (a == BLINK_PRESS && m == BLINK_CONTROL && c == 'v') { size_t n; const char *t = cb.paste(cb.user, &n); fprintf(stderr, "STUB pasted [%.*s]\n", int(n), t); }
}
void blink_focus(int f) { fprintf(stderr, "STUB focus %d\n", f); }
void blink_state(const char *t, const char *s, size_t n) { fprintf(stderr, "STUB %s %.*s\n", t, int(n < 60 ? n : 60), s); }
void blink_stop() { fprintf(stderr, "STUB stop\n"); }
}
