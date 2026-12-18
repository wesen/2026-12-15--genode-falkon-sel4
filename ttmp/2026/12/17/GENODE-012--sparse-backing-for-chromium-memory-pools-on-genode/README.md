# Sparse backing for Chromium memory pools on Genode

The [ticket](index.md) and [implementation diary](reference/01-implementation-diary.md) distinguish address reservation, RAM backing and quota. The [region-map control](scripts/02-region-map/README.md) is the measured test.

The [earlier probe sources](scripts/03-pool-probes/) record two alternative component entry points. Use one at a time in place of the region test main program in a private build. The calibration variant attaches individual pages. The smoke test exercises a pool reservation through release. The lab-specific shell script compiles the allocator against both compiler configurations. See [the checked imports](sources/sparse-pa01.txt).
