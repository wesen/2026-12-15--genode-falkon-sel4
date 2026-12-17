# The browser's seL4 mapping selectors on x86-64

**Scope.** This is a source-level experiment for the Genode 26.10 fork, the PC seL4 target and the single-process browser in the wb02 diagnostic. The boot log and arithmetic are observed. The proposed core has not been built or booted for this investigation.

## Recommendation

Try one more bit in the **number of leaf CNodes** on x86-64. Keep each CNode's size, the seL4 kernel configuration, process quotas, browser binary and filesystem budget unchanged. This is the smallest doubling already supported by the indexing logic. It changes every x86-64 `Vm_space`. It costs an additional 1 MiB of CNode backing per address space, plus bookkeeping. A per-browser policy would need conditional CNode construction, allocation, checks and cleanup, or a second specialization of the owning types.

In [vm_space.h, lines 43–80](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L43), replace only the definition of `NUM_LEAF_CNODES_LOG2`. The existing [platform code](../../../../../../genode/repos/base-sel4/src/core/platform.cc#L232) already uses this architecture guard.

```cpp
#ifdef __x86_64__
    NUM_LEAF_CNODES_LOG2 = 6,
#else
    NUM_LEAF_CNODES_LOG2 = (CONFIG_WORD_SIZE == 32) ? 6 : 5,
#endif
```

Add `static_assert(NUM_LEAF_CNODES_LOG2 <= VM_3RD_CNODE_SIZE_LOG2);` beside [the existing check on third-level count](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L432). The two assertions check that each level can index all children assigned to it.

## What the log establishes

The local `sources/wb02.log` reports `Physical memory per PD at most: 128M` at line 201. Line 537 identifies the 960 × 580 single-process temporary browser. To keep the observation reproducible while the guest is still running, this count ends at line 574.

| Milestone | Log lines | Cumulative browser selector flushes |
| --- | --- | ---: |
| File commit and first local frame | 539–544 | 1 |
| Genode.org commit and frame | 553–554 | 1 |
| Between Genode.org and Wikipedia commits | 560 | 2 |
| Wikipedia commit and first frame | 567–569 | 3 |
| Five further flushes | 570–574 | 8 |

The warning appears even on the local page. A frame after a flush demonstrates recovery. Counts alone cannot establish the size of the live working set or the time spent remapping. The separate filesystem experiment concerns `out of CAP`. Its reduction from 224 to zero for `ahci-0.3.fs` leaves the browser's selector geometry unchanged.

[Vm_space::_map_frame](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L232) allocates a fresh selector for a page-frame copy. A failed allocation triggers `out of selector`, evicts cached frame entries and retries once. The subsequent [registry insertion](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L278) can independently report `out of CAP` or `out of RAM`. [The host unmap callback](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L541) excludes the initial IPC buffer and certain thread-control mappings. [Page-table structures](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L325) also consume selectors and have their own allocation failure path. A flush evicts frame mappings and preserves backing storage. Repeated faults can therefore slow a responsive process without exhausting its RAM quota.

## Selector layout and arithmetic probe

The [core CSpace](../../../../../../genode/repos/base-sel4/src/core/include/core_cspace.h#L27) uses eleven of the 32 selector bits for its top-level index. The remaining 21 bits split into three seven-bit indices for the VM padding CNode, third-level CNode and leaf. Only part of each level is populated. [The leaf lookup](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L180) uses a dense allocator index. [The selector conversion](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L203) positions the third-level index above two full seven-bit fields.

| x86-64 quantity | Current | Trial |
| --- | ---: | ---: |
| Third-level CNodes | 8 | 8 |
| Leaves per third-level CNode | 32 | 64 |
| Slots per leaf | 128 | 128 |
| Page-frame and page-table slots | 32,768 | 65,536 |
| Nominal capacity at 4 KiB per slot | 128 MiB | 256 MiB |
| CNodes including the padding node | 265 | 521 |
| CNode backing bytes | 1,085,440 | 2,134,016 |
| Selector bitmap bytes | 4,096 | 8,192 |

I enumerated every dense index at both settings using the source formulas. Both had zero collisions, zero mismatches when decoding the fields and zero overflows into the PD index. The largest trial offset was 122,879. Reproduce the arithmetic independently of a guest build with this pseudocode.

```text
for n in [5, 6]:
    offsets = empty set
    for i from 0 through 2^(7+n+3) - 1:
        group = i >> (7+n)
        leaf = (i >> 7) & (2^n - 1)
        offset = (group << 14) | (i & (2^(7+n) - 1))
        require offset < 2^21 and offset not in offsets
        require (offset >> 14, (offset >> 7) & 127, offset & 127)
                equals (group, leaf, i & 127)
        insert offset into offsets
```

## Kernel and implementation costs

- [The PC recipe](../../../../../../genode/repos/base-sel4/lib/mk/spec/x86_64/kernel-sel4-pc.mk#L14) selects [X64_verified.cmake](file:///home/manuel/code/others/sculpt-lab/source/depot/genodelabs/src/base-sel4-x86/2026-12-16/src/kernel/sel4/configs/X64_verified.cmake#L23), then modifies several generated options. The preset sets the root CNode to 19 bits and the retype fan-out limit to 256. Those options remain unchanged by the recipe. Core's global selector allocator has 524,288 slots before reservations and consumption. [Each CNode creation](../../../../../../genode/repos/base-sel4/src/core/include/kernel_object.h#L80) retypes a single object. Increasing the number of calls does not require increasing the per-call fan-out. The application has a [separate CSpace](../../../../../../genode/repos/base-sel4/src/include/base/internal/capability_space_sel4.h#L105). Increasing its cap donation cannot create more VM leaf slots.
- [The x86-64 ABI](file:///home/manuel/code/others/sculpt-lab/source/depot/genodelabs/src/base-sel4-x86/2026-12-16/src/kernel/sel4/libsel4/sel4_arch_include/x86_64/sel4/sel4_arch/constants.h#L24) uses 4 KiB pages and 32-byte capability slots. [Cnode](../../../../../../genode/repos/base-sel4/src/core/include/cnode.h#L155) takes one untyped page for a dynamically constructed CNode. A seven-bit radix fills that page. Raising the leaf radix to eight would require 8 KiB, outside this allocation path. Raising the number of third-level CNodes instead would also double the leaf count but add eight unnecessary intermediate nodes per address space.
- [Construction](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L434) allocates all nodes up front. The trial spends 256 extra core selectors and 256 extra physical pages per VM space, even for small clients. [Destruction](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L497) must reclaim them. The [inline array](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L148) grows by 256 `Construct_cnode` objects and the bitmap by 4 KiB. [Platform_pd](../../../../../../genode/repos/base-sel4/src/core/include/platform_pd.h#L60) and [VM sessions](../../../../../../genode/repos/base-sel4/src/core/include/vm_session_component.h#L85) both embed this object. Check the built session size against [the 192 KiB x86-64 PD session donation](../../../../../../genode/repos/base/include/pd_session/pd_session.h#L69) including [allocator overhead](../../../../../../genode/repos/base/include/base/service.h#L163). Global physical backing and session-object size are separate costs.
- [Core's own VM space](../../../../../../genode/repos/base-sel4/src/core/platform.cc#L650) reserves twice the nominal frame capacity as dynamic virtual space. The trial grows this from 256 to 512 MiB. At [2 MiB per page table](../../../../../../genode/repos/base-sel4/src/core/spec/x86_64/arch_kernel_object.h#L25) this represents about 128 more page tables. Core's [static registry allocator](../../../../../../genode/repos/base-sel4/src/core/include/platform.h#L205) still has 384 backing blocks of 4 KiB. Watch for `core page table allocation failed`. Application frame metadata also grows with live mappings and can encounter the independent capability limit.
- A 256 MiB ceiling assumes every slot carries a data page. Page tables and pinned mappings reduce usable capacity. With eight third-level CNodes, the geometric upper bound at 128 leaves each is 512 MiB. This is an arithmetic bound only. Larger settings need their own quota, object size and boot tests. No browser performance gain, large-page support or verification result follows from changing this constant.

## Controlled test

1. Retain the current image. Rebuild a separate source archive for [base-sel4-x86](../../../../../../genode/repos/base-sel4/recipes/src/base-sel4-x86/content.mk) using [the base recipe](../../../../../../genode/repos/base/recipes/src/base_content.inc#L5). The original depot's `2026-12-16/src/core/include/vm_space.h` matched the fork byte for byte during this inspection. The [extract tool](../../../../../../genode/tool/depot/extract#L39) supports a fresh version for changed content. Check that the new archive is selected in the closure and that its rebuilt [core-sel4.a](../../../../../../genode/tool/run/boot_dir/sel4#L4) reaches the boot image. Preserve the old source and binary hashes. Verify the browser digest and kernel settings independently.
2. Boot the same KVM, RAM, display and disk-snapshot configuration. Require `Physical memory per PD at most: 256M` and successful startup of the same service set. Check for insufficient PD session memory, CNode construction failures, page-table errors and regressions in other components. The previous 128M line means the changed geometry never reached the guest.
3. Replay the file page, Genode.org and Wikipedia. Compare the browser's selector flushes at matched frames, counts for each other reason and PD, elapsed navigation-to-frame time, input response and screenshots. The [application closure](wb02-closure.txt) identifies the diagnostic being compared. Use the fixed local origin for repeatable navigation when external content changes.
4. Exercise browser replacement and subsequent navigation to check teardown. Fewer selector messages combined with more capability flushes, mapping failures, slow input or lost components would invalidate the improvement. If costs dominate, keep the original geometry and evaluate selectively allocating additional CNodes in a separate experiment.
