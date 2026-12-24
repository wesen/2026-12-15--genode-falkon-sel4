/* Ask a window to close, as a window manager does: quit WINDOW */
#include <X11/Xlib.h>
#include <stdlib.h>
int main(int argc, char **argv)
{
    Display *d = XOpenDisplay(0);
    if (!d || argc < 2) return 1;
    XEvent e = { .xclient = { .type = ClientMessage, .window = strtoul(argv[1], 0, 0), .format = 32,
        .message_type = XInternAtom(d, "WM_PROTOCOLS", 0), .data.l = { (long)XInternAtom(d, "WM_DELETE_WINDOW", 0) } } };
    XSendEvent(d, e.xclient.window, 0, 0, &e);
    XCloseDisplay(d);
    return 0;
}
