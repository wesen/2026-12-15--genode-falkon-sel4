/* A shell that attacks the window program, and an application that acts as a shell.
 * With --shell the role is in /service. An application with the role quiet reports its keys. */
#include "wire.h"
#include <chrono>
#include <cstdio>
#include <fcntl.h>
#include <poll.h>
#include <sys/mman.h>
#include <vector>
using namespace Wire;
static long now() { return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
struct Window { int id, w, h; };
static std::vector<Window> windows;
static int serial = 0, picture = 0, width = 0, height = 0;

static std::string layer(int id, int x, int y, int w, int h) {
    return "+ layer | id: " + std::to_string(id) + " | x: " + std::to_string(x) + " | y: " + std::to_string(y)
         + " | w: " + std::to_string(w) + " | h: " + std::to_string(h) + "\n";
}
static std::string scene(int focus, std::string const &layers, int s = -1) {
    return "scene | serial: " + std::to_string(s < 0 ? serial : s) + " | focus: " + std::to_string(focus) + "\n" + layers + "-\n";
}
static std::string good(int shift = 0) {
    std::string l;
    for (auto &w : windows) l += layer(w.id, 50 + 350 * (w.id - 1) + shift, 50, w.w, w.h);
    return scene(windows.empty() ? 0 : 1, l);
}
static bool say(std::string const &text) { return send(3, {SCENE, {0, 0, picture}}, text.data(), text.size()); }
static void ask(std::string const &text) { send(3, {COMMAND, {}}, text.data(), text.size()); }

int main(int argc, char **) {
    char role[32] {}; int f = open("/service", O_RDONLY); if (f < 0 || read(f, role, 31) <= 0) return 1;
    std::string const r(role); bool const shell = argc > 1, quiet = r == "quiet";
    Message m; std::string text; int fd = -1; long due = 0, attack = 0; int step = 0;
    for (;;) {
        pollfd q {3, POLLIN, 0};
        poll(&q, 1, r == "flood" && attack ? 0 : 50);
        if (q.revents) {
            if (receive(3, m, text, &fd, 0) != Received::MESSAGE) { fprintf(stderr, "%s: connection closed\n", role); return 0; }
            if (m.type == BUFFER) {
                width = m.v[0]; height = m.v[1]; picture = m.v[2];
                size_t const n = size_t(width) * size_t(height);
                auto *p = static_cast<unsigned *>(mmap(nullptr, n * 4, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0));
                for (size_t i = 0; i < n; ++i) p[i] = shell ? 0xff808080 : quiet ? 0xff4060c0 : 0xffc04040;
                munmap(p, n * 4); close(fd);
                if (shell) say(good()); else send(3, {DAMAGE, {0, height, picture}});
            }
            if (m.type == WINDOWS) {
                windows.clear(); sscanf(text.c_str(), "{\"serial\":%d", &serial);
                for (size_t at = 0; (at = text.find("{\"id\":", at)) != std::string::npos; ++at) {
                    Window w {}; auto const size = text.find("\"w\":", at);
                    if (sscanf(text.c_str() + at, "{\"id\":%d", &w.id) == 1 && sscanf(text.c_str() + size, "\"w\":%d,\"h\":%d", &w.w, &w.h) == 2) windows.push_back(w);
                }
                say(good());
                if (windows.size() && !due) due = now() + 1000;
            }
            if (quiet && m.type == KEY && m.v[2] == 1) fprintf(stderr, "quiet: key %d\n", m.v[0]);
            if (quiet && m.type == BUFFER && m.v[2] > 1) fprintf(stderr, "quiet: new size %d x %d\n", width, height);
            if (m.type == PASTED) fprintf(stderr, "%s: pasted without focus: [%s]\n", role, text.c_str());
            if (m.type == CLOSE) { fprintf(stderr, "%s: asked to close\n", role); return 0; }
        }
        if (!shell && r == "intruder" && !due) due = now() + 1200;
        if (!due || now() < due) continue;
        if (!attack) { attack = now(); fprintf(stderr, "%s: begins\n", role); }
        int const w = windows.empty() ? 300 : windows[0].w, h = windows.empty() ? 300 : windows[0].h;
        if (r == "scenes" && !step++) {
            std::string const ok = layer(1, 50, 50, w, h); std::string many;
            for (int i = 0; i < 1500; ++i) many += layer(0, i % 700, i % 300, 3, 3);
            std::string const wrong[] = {
                "", "x", "scene", "scene |", "-\n", scene(1, ok).substr(0, 60), std::string(1000, '\0'), std::string(120000, '+'),
                scene(1, layer(1, 50, 50, w + 1, h)), scene(1, layer(1, 50, 50, w, 8000)), scene(1, layer(1, 50, 50, -5, -5)),
                scene(1, layer(99, 50, 50, w, h)), scene(1, layer(-1, 50, 50, w, h)), scene(1, ok + ok),
                scene(1, layer(1, 5000, 50, w, h)), scene(1, layer(1, -2147483647, -2147483647, w, h)), scene(1, layer(1, 2147483647, 2147483647, w, h)),
                scene(99, ok), scene(1, ""), scene(1, many + ok), scene(1, layer(0, 0, 0, 2147483647, 2147483647) + ok + "+ layer | id: 1e9\n"),
                "scene | serial: " + std::to_string(serial) + " | focus: 1\n+ layer | id: 99999999999999999999 | x: 1 | y: 1 | w: 1 | h: 1\n-\n",
                scene(1, layer(1, 60, 60, w, h), serial + 1), scene(1, layer(1, 60, 60, w, h), 0),
            };
            for (auto &s : wrong) say(s);
            for (int const v : {-1, height + 1, 2147483647}) send(3, {SCENE, {0, v, picture}}, good().data(), good().size());
            fprintf(stderr, "scenes: %zu wrong ones sent\n", std::size(wrong));
        }
        if (r == "commands" && !step++) {
            for (char const *c : {"", "x", "request", "request | id: 1", "request | id: 99 | width: 0 | height: 0\n-\n", "request | id: 0 | width: 0 | height: 0\n-\n",
                                  "request | id: -1 | width: 0 | height: 0\n-\n", "request | id: 1 | width: -7 | height: 5\n-\n", "request | id: 1 | width: 0 | height: 5\n-\n"}) ask(c);
            for (int i = 0; i < 3000; ++i) ask("request | id: 1 | width: " + std::to_string(200 + i % 200) + " | height: " + std::to_string(i % 3 ? 100 + i % 300 : i % 2 ? 8192 : 2147483647) + "\n-\n");
            ask("request | id: 1 | width: 300 | height: 300\n-\n");
            send(3, {COPY, {}}, "stolen clipboard", 16); send(3, {PASTE, {}});
        }
        if (r == "flood") { ++step; say(good(step % 40)); if (now() > attack + 5000) { fprintf(stderr, "flood: %d scenes\n", step); say(good()); due = now() + 100000; } }
        if (r == "deaf") pause();
        if (r == "big") { std::string const s(150000, 'x'); say(s); }
        if (r == "gone") return 5;
        if (r == "intruder" && !step++) {
            serial = 2; std::string const all = "+ layer | id: 2 | x: 0 | y: 0 | w: 300 | h: 300\n";
            for (serial = 0; serial < 8; ++serial) say(scene(2, all));
            ask("request | id: 1 | width: 0 | height: 0\n-\n"); ask("request | id: 1 | width: 100 | height: 100\n-\n");
            send(3, {QUIT + 40, {}}); fprintf(stderr, "intruder: ends\n");
        }
    }
}
