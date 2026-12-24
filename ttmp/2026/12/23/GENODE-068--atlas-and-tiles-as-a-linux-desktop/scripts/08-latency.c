/* Time from an input event to the first changed pixel in a part of the screen.
 * 08-latency key X Y W H COUNT              press and release the key "a"
 * 08-latency move FROM-X FROM-Y X Y W H COUNT   hold the button and move the pointer by 7 pixels
 * gcc -O2 -Wall 08-latency.c -lX11 -lXtst */
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/extensions/XTest.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }
static int order(const void *a, const void *b) { double x = *(double *)a, y = *(double *)b; return (x > y) - (x < y); }
static Display *d; static int x, y, w, h;
static XImage *look(void) { return XGetImage(d, DefaultRootWindow(d), x, y, w, h, AllPlanes, ZPixmap); }
static int same(XImage *a, XImage *b) { return !memcmp(a->data, b->data, (size_t)a->bytes_per_line * (size_t)h); }
int main(int argc, char **argv)
{
    if (argc < 7 || !(d = XOpenDisplay(0))) return 1;
    int const move = !strcmp(argv[1], "move"), first = move ? 4 : 2;
    x = atoi(argv[first]); y = atoi(argv[first + 1]); w = atoi(argv[first + 2]); h = atoi(argv[first + 3]);
    int const count = atoi(argv[first + 4]);
    int px = move ? atoi(argv[2]) : 0, py = move ? atoi(argv[3]) : 0, missed = 0, n = 0;
    KeyCode const key = XKeysymToKeycode(d, 'a');
    double *t = calloc((size_t)count, sizeof(*t)), looks = now();
    for (int i = 0; i < 20; i++) XDestroyImage(look());
    looks = (now() - looks) / 20;
    if (move) { XTestFakeMotionEvent(d, -1, px, py, 0); XTestFakeButtonEvent(d, 1, True, 0); XSync(d, 0); usleep(300000); }
    for (int i = 0; i < count; i++) {
        XImage *before = look(); double const start = now();
        if (move) { px += i / 20 % 2 ? -7 : 7; XTestFakeMotionEvent(d, -1, px, py, 0); }
        else { XTestFakeKeyEvent(d, key, True, 0); XTestFakeKeyEvent(d, key, False, 0); }
        XFlush(d);
        for (;;) {
            XImage *after = look(); int const equal = same(before, after); XDestroyImage(after);
            if (!equal) { t[n++] = now() - start; break; }
            if (now() - start > 400) { missed++; break; }
        }
        XDestroyImage(before);
        usleep(60000);
    }
    if (move) XTestFakeButtonEvent(d, 1, False, 0);
    XSync(d, 0);
    qsort(t, (size_t)n, sizeof(*t), order);
    if (n) printf("median %.1f ms, 9 of 10 below %.1f, longest %.1f, %d without change, one look %.2f ms\n", t[n / 2], t[n * 9 / 10], t[n - 1], missed, looks);
}
