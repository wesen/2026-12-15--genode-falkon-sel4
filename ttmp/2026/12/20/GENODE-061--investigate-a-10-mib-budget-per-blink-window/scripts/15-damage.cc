// Build with -I <Genode>/repos/gems/experiments/blink/src/app/blink_window.
// Compare a complete render to every possible band height for small frames.
#include "damage.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <vector>

using namespace Blink_window;

static void check(unsigned h, unsigned width, unsigned pitch, unsigned rows,
                  bool repaint, unsigned mask)
{
    std::vector<unsigned char> src(pitch*h, 0), reference(pitch*h, 0x55);
    for (unsigned i = 0; i < h; ++i) {
        bool const dirty = (mask >> (i % 8)) & 1;
        std::fill_n(&src[i*pitch], width, dirty ? 0x33 : 0x55);
    }
    auto result = reference;
    auto const full = copy_changes(reference.data(), src.data(), width, pitch, h, repaint);
    Damage total {};
    for (unsigned i = 0; i < h; i += rows)
        total.append(i, copy_changes(&result[i*pitch], &src[i*pitch], width, pitch,
                                     std::min(rows, h-i), repaint));
    assert(result == reference && total.rows == full.rows && total.past == full.past);
    assert(!total.rows || total.first == full.first);
}


int main()
{
    unsigned count = 0;
    // Exhaustive byte masks cover eight rows. The actual dimensions below
    // also exercise a non-divisible last band and a wider retained stride.
    for (unsigned h = 1; h <= 8; ++h)
        for (unsigned rows = 1; rows <= h; ++rows)
            for (unsigned mask = 0; mask < (1U << h); ++mask)
                for (bool repaint : {false, true}) {
                    check(h, 4, 8, rows, repaint, mask);
                    ++count;
                }
    for (unsigned h : {768,1023,1080})
        for (unsigned rows : {1U, 64U, 128U, 256U, h})
            for (unsigned mask : {0,1,129,255}) {
                check(h, 952*4, 1920*4, rows, false, mask);
                ++count;
            }
    std::printf("%u row coverage and pixel comparisons passed\n", count);
}
