# Why each Blink window retains almost 1 GiB for two 256 MiB pools

**17 December 2026.** This investigation covers the two x86-64 seL4 Sculpt processes in the earlier-object diagnostic image, and the compiled allocator objects of the independent GN target. Only the diagnostic image supplied guest measurements. The initial analysis below preceded the change. The final section records the paired guest test.

## The guest reports both allocations

Sculpt's [manager](../../../../../../genode/repos/gems/src/app/sculpt_manager/main.cc#L2692) reads the child's used RAM and capability count. [The diagnostic summary](diagnostic-guest.txt) records sampled maxima of 1,181,450,240 bytes for Alpha and 1,181,077,504 for Beta. These are Genode accounting samples, separate from the guest's total RAM or the browser's live JavaScript heap.

The local serial log, `sources/eblink01.log`, captures the following sequence independently in each child. The middle row supplies the baseline for both subtractions.

| Event | Alpha line | Beta line | RAM used in each child | Caps |
| --- | ---: | ---: | ---: | ---: |
| First mapping | 680 | 691 | 561,917,952 | 270 |
| First mapping released | 683 | 694 | 25,047,040 | 269 |
| Larger mapping installed | 687 | 698 | 1,098,784,768 | 270 |

The first mapping accounts for exactly 536,870,912 bytes and the second for 1,073,737,728. The first allocation was returned before the second. The warning at lines 685 and 697 appears after ICU initialization and before resource loading completes. Each charge matches one RAM dataspace. The evidence rules out both a retained pair of allocations and an explanation based solely on unused virtual address space.

## Trace the request

1. [The renderer](../../../../../../genode/repos/gems/experiments/blink/renderer/document.cc#L230) calls [Platform::InitializeBlink](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/third_party/blink/renderer/platform/exported/platform.cc#L147) before the controller initializes V8. [WTF::Partitions](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/third_party/blink/renderer/platform/wtf/allocator/partitions.cc#L120) constructs a buffer allocator. [PartitionAllocator::init](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/base/allocator/partition_allocator/src/partition_alloc/partition_alloc.cc#L115) enters [PartitionRoot::Init](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/base/allocator/partition_allocator/src/partition_alloc/partition_root.cc#L960). This path suffices to initialize the process-wide pools. The serial trace does not establish which thread reaches the initializer first.
2. The target defines [FreeBSD and Genode](../../../../../../genode/repos/gems/experiments/native_html/gn/BUILD.gn#L25). [Chromium's BSD branch](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/build/build_config.h#L94) and [the port's constants](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/base/allocator/partition_allocator/src/partition_alloc/partition_alloc_constants.h#L315) give each pool 256 MiB. [PartitionAddressSpace::Init](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/base/allocator/partition_allocator/src/partition_alloc/partition_address_space.cc#L138) requests a single 512 MiB inaccessible mapping aligned to 512 MiB, with the backup-reference-pointer pool immediately after the regular pool. [Membership checks](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/base/allocator/partition_allocator/src/partition_alloc/partition_address_space.h#L160) depend on this alignment.
3. [AllocPagesWithAlignOffset](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/base/allocator/partition_allocator/src/partition_alloc/page_allocator.cc#L174) makes one exact attempt on this port. It frees a misaligned result and retries with `length + align - page_granularity`. Both length and alignment are 2²⁹ and granularity is 4,096 bytes. The retry therefore costs 2³⁰ − 4,096 bytes. [TrimMappingInternal](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/base/allocator/partition_allocator/src/partition_alloc/page_allocator_internals_posix.h#L291) advances the returned pointer but skips releasing both sides on Genode.

### Check both builds independently

[The diagnostic script](../scripts/01-earlier-objects.py#L15) selected an earlier source-built controller closure compiled with `TOOLKIT_QT`. Its `build/blink-link/objects.rsp` line 2685 includes `liballocator_core.a`. [The independent build](../../../../../../genode/repos/gems/experiments/blink/build#L8) uses a private GN tree and its own objects. Both allocator rules resolved to the same underlying Chromium sources at inspection. The earlier and current object files independently confirm the same request.

Reproduce the read-only comparison from the Genode source root, `/home/manuel/code/others/sculpt-lab/source`.

```bash
old=depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a.build/qt6/webengine/spec/x86_64/src/core/RelWithDebInfo/x86_64
pa=base/allocator/partition_allocator/src/partition_alloc
for output in "$old" build/blink/out; do
    objects="$output/obj/$pa/allocator_core"
    grep -E 'HAS_64_BIT_POINTERS|USE_PARTITION_ALLOC_AS_MALLOC|GLUE_CORE_POOLS|ENABLE_POINTER_COMPRESSION' \
        "$output/gen/$pa/partition_alloc_buildflags.h"
    objdump -drC --no-show-raw-insn "$objects/partition_address_space.o" |
        grep -A35 'PartitionAddressSpace::Init()>:' | grep -E '20000000|AllocPages'
    objdump -drC --no-show-raw-insn "$objects/page_allocator.o" |
        grep -E '0x1002,|0x1000\(|[[:space:]]mmap$'
done
```

Both objects pass `0x20000000` in the two size registers and call `AllocPages`. Both use anonymous private flags `0x1002` and subtract `0x1000` when sizing the retry. Both flag sets enable 64-bit pointers and glued pools and disable pointer compression and global malloc replacement. Disabling malloc replacement therefore leaves Blink's explicit partitions active.

## The packaged libc has the required extension

[The Blink package](../../../../../../genode/repos/gems/experiments/blink/pkg/archives#L6) selects `cproc/src/libc/2026-10-27-a`. The stock [libports implementation](../../../../../../genode/repos/libports/src/lib/libc/file_operations.cc#L598) follows a different allocation path. Both libc versions can appear in the image closure.

* The [Blink mmap node](../../../../../../genode/repos/gems/experiments/blink/raw/blink.config#L29) sets the default alignment to 2²¹ and enables [managed mappings](file:///home/manuel/code/others/sculpt-lab/source/depot/cproc/src/libc/2026-10-27-a/src/lib/libc/internal/config.h#L52). This libc [creates a 16 GiB region map](file:///home/manuel/code/others/sculpt-lab/source/depot/cproc/src/libc/2026-10-27-a/src/lib/libc/file_operations.cc#L118).
* [Anonymous mmap](file:///home/manuel/code/others/sculpt-lab/source/depot/cproc/src/libc/2026-10-27-a/src/lib/libc/file_operations.cc#L663) reads the alignment from the upper byte of the flags, falling back to the component default if zero. It allocates a RAM dataspace for the full page-rounded length, chooses an aligned address and attaches the dataspace. The temporary `align_log2` calculated from length at lines 715–718 is unused. The actual call at line 725 takes `align` from flags or configuration. In the staged cproc `libc.lib.so`, the mmap entry at `0x195040` shifts by 24 bits at `0x195092`.
* [Anonymous munmap](file:///home/manuel/code/others/sculpt-lab/source/depot/cproc/src/libc/2026-10-27-a/src/lib/libc/file_operations.cc#L827) looks up the original base and releases the whole dataspace. Unmapping the prefix would release the desired middle as well. An interior address misses the registry. The later warning for `0x445a1b000` at log lines 708 and 714 has no identified caller. Track it separately.

## Focused change and acceptance test

Use the [Blink patch overlay](../../../../../../genode/repos/gems/experiments/blink/configure.py#L53) for [page_allocator_internals_posix.h](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/base/allocator/partition_allocator/src/partition_alloc/page_allocator_internals_posix.h#L198). Keep the depot pristine. For the Genode 64-bit glued-pool configuration, identify the anonymous unhinted partition mapping with `fd == -1`, `PageTag::kPartitionAlloc`, inaccessible permissions and `length == PartitionAddressSpace::CorePoolsSize()`. This call uses zero alignment offset. Add [MAP_ALIGNED](file:///home/manuel/code/others/sculpt-lab/source/depot/cproc/api/libc/2026-10-27/include/libc/sys/mman.h#L109) using [the existing pool exponent expression](file:///home/manuel/code/others/sculpt-lab/source/build/blink/tree/base/allocator/partition_allocator/src/partition_alloc/compressed_pointer.h#L81).

```cpp
map_flags |= MAP_ALIGNED(std::countr_zero(PartitionAddressSpace::CorePoolsSize()));
```

Include `<bit>` and the partition address-space declaration. Keep the original validation and retry. The component-wide alternative `align_log2: 29` gives only 32 possible starting addresses in 16 GiB, even for tiny requests. Reducing pool size would also change capacity. Neither is needed here.

1. Boot the independent target unchanged as a control using [03-boot.sh](../scripts/03-boot.sh). Record flags, length, returned base and the child's RAM samples. Use identical guest and document settings for the patched build. Keep separate serial logs and image names.
2. For the candidate expect flags `0x1d001002` for this request, a nonzero base with `base % 536870912 == 0`, one 536,870,912-byte charge per child and no matching fallback. If flags change but the base is misaligned, check the routed libc and managed mapping configuration. If the warning disappears without lower RAM usage, the guest accounting contradicts the predicted savings.
3. [Replay input and close Beta](../scripts/04-monitor.py), then run [05-check.py](../scripts/05-check.py) against each serial log. Require both first frames, independent model updates and Alpha reaching 64 after Beta exits. Inspect the raw logs separately for `munmap`, allocation errors and mapping cache flushes. The checker permits warnings.
4. The expected saving relative to an otherwise identical fallback is 536,866,816 bytes per child. Applied only as arithmetic to the earlier maxima, this predicts 644,583,424 and 644,210,688 bytes. Compare the independent control with its own patched run. A changed binary or different sampling intervals can change the maxima.

**Later.** Investigate the separate unmap warning with base and length traces. Further reducing the 512 MiB of backing would require a separate pool-capacity or demand-allocation study.

## Test result on the paired diagnostic images

I compiled the alignment expression in both target configurations with [06-allocator.py](../scripts/06-allocator.py) and `--probe`. Both evaluated `MAP_ALIGNED` to `0x1d000000`. With the patch in place, both compiler invocations produced a mapping instruction with the complete flags `0x1d001002`. A [direct object link](../scripts/07-relink.sh) put the modified allocator ahead of the old archive. I checked the unstripped executable in the target build directory. The instruction in `SystemAllocPagesInternal` at `0x1015adb` loads the same flags. This establishes which definition the diagnostic executable includes. We did not instrument the returned address.

Sculpt's serial records give the following observations. “Maximum” means the largest value observed in periodic samples over this test, not a continuous high-water measurement. The [disk check](aligned-disk.txt) records the exact image and binary hashes. The [guest log extract](aligned-guest.txt) gives the key event sequence.

| Process | Original maximum, bytes | Aligned maximum, bytes | Decrease, MiB | Caps at original / aligned maximum |
| --- | ---: | ---: | ---: | ---: |
| Alpha | 1,181,450,240 | 638,214,144 | 518.0703 | 619 / 599 |
| Beta | 1,181,077,504 | 637,857,792 | 518.0547 | 590 / 574 |

Each process reached 561,909,760 bytes at 268 caps just after ICU. The next two samples for Alpha were 562,884,608 and 630,927,360. The fallback warning appeared twice in the control and zero times with alignment. The extra 6,369,280 and 6,352,896 bytes of reduction beyond the pool arithmetic remain unattributed. A changed executable, allocation order, and sample timing can affect that comparison. Both versions still report a separate `munmap` lookup warning in each child. The control logged 123 mapping cache flushes and the new run 74. The observation periods differ, so these counts do not measure comparative throughput.

I replayed the control's mouse movements, numeric edits and keys, then [checked the serial trace](../scripts/05-check.py). Alpha reached 50 while Beta reached 110. Beta exited cleanly and Alpha reached 64. ImageMagick `compare -metric AE` counted **zero differing pixels** between the control and aligned runs for [both counters after input](screenshots/aligned-both.png) and for [the surviving window](screenshots/aligned-surviving.png). Initial frames differed by 47,626 pixels. Startup and first focus were not synchronized across runs.

For the separate build, run [08-replay.py](../scripts/08-replay.py) from the Genode root with the monitor name, serial log, unused frame prefix and `--timeout` in seconds set to the operator's test budget. It waits for serial evidence before each dependent action. This paired test used the earlier-object graph. Its results qualify the platform change for integration in the clean graph. They do not constitute a boot of that graph.
