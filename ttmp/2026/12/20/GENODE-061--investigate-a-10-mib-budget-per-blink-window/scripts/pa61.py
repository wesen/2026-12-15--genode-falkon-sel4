"""Private GENODE-061 probes in the existing Genode PA implementation."""
from phases import edit


def decommit(code):
    # The API permits changing permissions even with kAllowKeepForPerf.
    # Pair the change with both recommit paths. Do not touch discard-only
    # hints, whose caller may still read an accessible address.
    marker = '    PageAccessibilityDisposition accessibility_disposition) {'
    assert code.count(marker) == 3
    for sig in ('void DecommitSystemPagesInternal(', 'void RecommitSystemPagesInternal(',
                'bool TryRecommitSystemPagesInternal('):
        start = code.index(sig)
        stop = code.index('{', start)
        assert code[start:stop+1].endswith(marker)
    return code.replace(marker, marker + '''
#if BUILDFLAG(IS_GENODE)
  // Honor PA's actual decommit by using the Genode pool's paired
  // inaccessible/read-write transitions, including the two retry paths.
  accessibility_disposition = PageAccessibilityDisposition::kRequireUpdate;
#endif''')


def report(code):
    # Bit_array::get(index, width) asks whether ANY bit is set. Compute
    # backing sizes at all powers of two from 1..32 pages in each active
    # superpage. All sizes divide a superpage and the pool is aligned.
    old = '''        for (size_t i = 0; i < PAGES; i += SUPER / PAGE)
            if (pool->mapped.get(i, SUPER / PAGE) == true) ++supers;'''
    return edit(code, (old, '''        size_t amount[6] {};
        for (size_t i = 0; i < PAGES; i += SUPER / PAGE) {
            if (pool->mapped.get(i, SUPER / PAGE) != true) continue;
            ++supers;
            for (unsigned shift = 0; shift < 6; ++shift) {
                size_t const n = 1UL << shift;
                for (size_t j=i; j<i+SUPER/PAGE; j+=n)
                    if (pool->mapped.get(j, n) == true) amount[shift] += n * PAGE;
            }
        }
        log("MAP61 bytes=",amount[0]," k8=",amount[1]," k16=",amount[2],
            " k32=",amount[3]," k64=",amount[4]," k128=",amount[5],
            " actual=",CHUNK*chunks," unit=",CHUNK," table=",sizeof(pool->backing));'''))
