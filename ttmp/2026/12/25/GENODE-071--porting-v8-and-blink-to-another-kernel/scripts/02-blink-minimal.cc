/* The smallest useful Blink program: one page of HTML from memory, one picture
 * in memory, written as a PPM file. No window, no application, no socket.
 *
 * usage: blink-minimal DIRECTORY PAGE.HTML OUT.PPM [WIDTH HEIGHT]
 * DIRECTORY has icudtl.dat, blink_resources.pak and blink_strings_en-US.pak.
 * Fontconfig reads /etc/fonts/fonts.conf. With BLINK_JITLESS in the environment
 * V8 makes no machine code at run time. */
#include "blink/renderer/document.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>
#include <unistd.h>
#include <v8.h>
#include <vector>

static void mark(char const *s) { if (write(2, s, strlen(s))) { } }

static std::string read(std::string const &path)
{
    std::ifstream f(path, std::ios::binary);
    if (!f) { perror(path.c_str()); exit(1); }
    return {std::istreambuf_iterator<char>(f), {}};
}

int main(int argc, char **argv)
{
    if (argc < 4) return 2;
    std::string const dir = argv[1], icu = dir + "/icudtl.dat";
    static std::string const resources = read(dir + "/blink_resources.pak"),
                             strings = read(dir + "/blink_strings_en-US.pak"), html = read(argv[2]);
    int const width = argc > 5 ? atoi(argv[4]) : 800, height = argc > 5 ? atoi(argv[5]) : 500;
    auto bytes = [] (std::string const &s) {
        return Blink_pack {reinterpret_cast<unsigned char const *>(s.data()), s.size()}; };
    Blink_packs const packs {bytes(resources), bytes(strings)};
    Blink_callbacks calls {};
    calls.log = [] (void *, char const *s) { fprintf(stderr, "blink %s\n", s); };
    calls.publish = calls.request = calls.copy = [] (void *, char const *, size_t) { };
    calls.paste = [] (void *, size_t *n) { *n = 0; return ""; };

    using Clock = std::chrono::steady_clock;
    auto ms = [] (auto t) { return std::chrono::duration<double, std::milli>(t).count(); };
    if (getenv("BLINK_JITLESS")) v8::V8::SetFlagsFromString("--jitless");
    mark("== start\n");
    auto const begin = Clock::now();
    if (!blink_start(&calls, html.data(), html.size(), icu.c_str(), &packs, width, height)) return 1;
    auto const started = Clock::now();
    mark("== paint\n");
    std::vector<unsigned char> pixels(size_t(width) * height * 4);
    Blink_raster const raster {pixels.data(), size_t(width) * 4, pixels.size(), nullptr, nullptr};
    blink_pump();
    if (!blink_paint(&raster)) return 1;
    auto const painted = Clock::now();
    mark("== more\n");
    for (int i = 0; i < 40; i++) { blink_pump(); if (blink_animation_due()) blink_paint(&raster); usleep(10000); }
    mark("== end\n");

    FILE *out = fopen(argv[3], "wb");
    if (!out) return 1;
    fprintf(out, "P6 %d %d 255\n", width, height);
    for (size_t i = 0; i < pixels.size(); i += 4) {
        unsigned char const rgb[] {pixels[i + 2], pixels[i + 1], pixels[i]};
        fwrite(rgb, 3, 1, out);
    }
    fclose(out);
    printf("start %.0f ms, first picture %.0f ms\n", ms(started - begin), ms(painted - started));
    fflush(stdout);
    _exit(0);
}
