# A controlled x86-64 seL4 selector experiment

**Result on 2026-12-17.** Two pairs of private Genode guests verified the same 192 MiB allocation twice. The installed core flushed the selector cache six times per boot. The candidate completed the same work without a mapping-cache warning. This supersedes the 64-leaf proposal in [the pre-build analysis](08-selectors.md). That layout failed during early boot.

The experiment covers the PC x86-64 Genode 26.10 seL4 configuration, 4 KiB pages, one guest application, and the pinned binaries below. The kernel, loader, init, test executable, guest RAM and application quotas were held constant. The test measures mapping behavior and data integrity. It makes no claim about browser latency, multi-process capacity or peak RAM.

## What changed

[Vm_space](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L43) owns CNodes, which are arrays of capability slots. The same selector allocator supplies slots for frame copies and paging structures. Emptying the frame cache can free slots without freeing the application's data. A later reference to a page then needs a new mapping.

| Quantity per address space | Installed | First trial | Bootable trial |
| --- | ---: | ---: | ---: |
| Third-level CNodes | 8 | 8 | 16 |
| Leaf CNodes per branch | 32 | 64 | 32 |
| Slots per leaf | 128 | 128 | 128 |
| Frame and table slots | 32,768 | 65,536 | 65,536 |
| Nominal frame capacity | 128 MiB | 256 MiB | 256 MiB |
| CNodes with padding | 265 | 521 | 529 |
| CNode backing at 4 KiB each | 1,060 KiB | 2,084 KiB | 2,116 KiB |

The bootable change sets `NUM_CNODE_3RD_LOG2 = 4` for `__x86_64__` and checks that the leaf count fits the third-level radix. All other architectures keep the original branch count. Each [CNode constructor](../../../../../../genode/repos/base-sel4/src/core/include/cnode.h#L155) takes one untyped page. The added 264 nodes cost 1,056 KiB and 264 core selectors per address space. The selector bitmap grows by 4 KiB, plus storage for the additional CNode objects. [Core's dynamic virtual area](../../../../../../genode/repos/base-sel4/src/core/platform.cc#L650) grows from 256 to 512 MiB. The private kernel retains `CONFIG_WORD_SIZE = 64` and `CONFIG_ROOT_CNODE_SIZE_BITS = 19`. The kernel bytes exactly match the installed image.

The formula in [the selector conversion](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L211) becomes `(vm_id << 21) | ((index >> 12) << 14) | (index & 4095)`. Enumerating all indices 0 through 65,535 for core gave 65,536 distinct selectors in 16 branches, from `0x200000` through `0x23cfff`. Decoding the three seven-bit fields recovered the expected branch, leaf and entry every time. This is an arithmetic check. Paging structures and existing mappings also use slots, so the usable application working set is below 256 MiB.

### Why the first trial failed

In the [Vm_space constructor](../../../../../../genode/repos/base-sel4/src/core/include/vm_space.h#L443), core fills a third-level CNode with all of its leaves before linking that CNode into the padding CNode. With 64 leaves, the first private candidate failed in `sources/selector-probe01.log` at lines 255–259.

```text
Attempted to invoke a null cap #2097152.
Error: seL4_*_Page_Map 0x122000->0x3b32000 returned 2
Warning: mapping failed 0x122000 -> 0x3b32000 core
Error: local map in core failed
Error: Cnode construction failed
```

The null selector is exactly the first slot of [core VM 1](../../../../../../genode/repos/base-sel4/src/core/include/core_cspace.h#L57). While allocating CNodes, [the allocator](../../../../../../genode/repos/base/src/core/core_mem_alloc.cc#L36) can need [a local mapping during platform construction](../../../../../../genode/repos/base-sel4/src/core/platform.cc#L60). The failure is consistent with needing that slot before its branch is linked. Keeping 32 leaves restores the original installation point. The extra eight intermediate nodes cost 32 KiB per VM compared with the failed layout. Changing the constructor order would need a separate review of partially constructed state and cleanup.

## Guest and observations

[The probe](../scripts/09-selector-test/src/test/selector_pages/main.cc) allocates a cached, attached RAM dataspace of 192 MiB, halfway between the two nominal limits. It writes one volatile 32-bit word at the start of each of the 49,152 pages, then rereads them in order. The pattern encodes the pass number and page index. The scope ends before the second allocation, which exercises detach, release and reuse. The guest processes 98,304 page checks. It samples one word per page.

[The run file](../scripts/09-selector-test/run/selector_pages.run) grants 256 MiB to leave 64 MiB for the loader, runtime and metadata. It grants 2,048 caps so that the [frame and table registry slabs](../../../../../../genode/repos/base-sel4/src/core/include/page_table_registry.h#L143) can grow independently of the tested selector limit. Neither paired run showed a capability or RAM flush. QEMU used the Genode PC default of 800 MiB with KVM, a Q35 machine and one virtual CPU. The guest has only LOG, PD, CPU and ROM routes. The second pair allows twice the original 60-second wait because the baseline took most of that interval on this build host.

| Local record | Core | Init budget | Confirmed result |
| --- | --- | --- | --- |
| `selector-probe01.log` | 8 × 64 | Did not reach init | First-slot failure above |
| `selector-probe02.log` | Installed, then 16 × 32 via direct private copy | 475 then 474 MiB | Both pass, 6 then 0 flushes |
| `selector-probe03.log` | Installed, then 16 × 32 via run-tool include | 475 then 474 MiB | Both pass, 6 then 0 flushes |

In the final log, the banners appear at lines 120 and 271, the final pass markers at 141 and 286, and the two archive digests at 165–166. Both init banners report 523,288 caps. The displayed MiB figure is rounded and covers the system at init startup. It does not measure the cost of every VM in Sculpt.

```text
original: 128 MiB, two verified passes, 6 selector flushes
candidate: 256 MiB, two verified passes, 0 selector flushes
```

## Build and repeat

Use the prepared Genode checkout with its ports, Genode 25.05 x86 cross compiler, CMake virtual environment, disk boot templates and KVM. The scripts use the existing source-built depot loader and init. The private build creates its own kernel and core. Run from the source checkout. Supply the absolute ticket path for the checkout in use.

```bash
ticket=/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/17/GENODE-009--a-qt-free-chromium-browser-for-genode
probe="$ticket/scripts/09-selector-test"
tmux -L sculpt-lab new-session -d -s svcselector -c "$(pwd -P)" \
    "$probe/build.sh >$ticket/sources/selector-build.log 2>&1 && \
     $probe/probe.sh >$ticket/sources/selector-probe.log 2>&1 && \
     python3 $probe/check.py $ticket/sources/selector-probe.log >$ticket/sources/selector-check.log 2>&1"
```

[build.sh](../scripts/09-selector-test/build.sh) uses a private build below `sources/local/selectors`, two Make jobs, one compiler inside the seL4 Ninja job and `-O2 -g0`. The directory used 77 MiB after the paired test. [probe.sh](../scripts/09-selector-test/probe.sh) runs each guest with the same Genode build and run tools. [check.py](../scripts/09-selector-test/check.py) checks both banners, baseline identity, a changed archive, identical test executables, both pass markers and the warning counts. It requires at least one baseline selector flush and zero candidate mapping-cache warnings.

### Using the private core for a Sculpt A/B image

The [run-tool include](../scripts/09-selector-test/selector-core.inc) uses Tcl's execution trace when [build_core](../../../../../../genode/tool/run/run#L1292) is entered. It skips the optional debug link. On the boot link it replaces only `[run_dir]/genode/core-sel4.a`, after depot import, and prints both SHA-256 values. Prepend `--include $probe/selector-core.inc` to the existing `RUN_OPT` value of the packer's Make invocation for the candidate only. Use the absolute file name. Do not change the production packer. Keep the original image and use a different destination for the trial.

The include has been tested on the private guest. The normal Sculpt image command has its own writes to the shared build and image directory. The include leaves depot archives alone. Its intervention is absent from Sculpt's package manifest, so retain the staged hash and the guest banner with the resulting image. A reproducible release needs the updated base source package and matching debug archive.

| Artifact | SHA-256 |
| --- | --- |
| seL4 kernel, installed and private | `e754b11fd176f388e7b5d53f67b04e9bb2c749ce0f9cfdd7787f093d291d7015` |
| Loader from base-sel4-x86 2026-12-16 | `79e36600681775b60b9c7bcf20f8c5f0f546fb04c7a701f0b0b6ca33401f8952` |
| init 2026-10-26 | `5f386f35ba9a32f51a336e5f40ade697c699793824a69a018493c035a3ca585f` |
| selector_pages | `41034d76cd36523a2f290fc76432593dfad3aeb2bce2be816060c2c0c644ffc1` |
| Installed core | `d93c4dfbf5cd57f464c9b3bfd91e1a5dc3a8da18923de3b39829e25e32f795b5` |
| Failed 8 × 64 core | `b8cdca92d0d0afce38bc1e4158c98b271df6370e8ef01718aceab32127469c41` |
| Tested 16 × 32 core | `9fe8a5c299ad5ecb163815a4399d213867e09364cbf8e1316782a0c03a9129d7` |
| Tested vm_space.h | `b3bdbf66107163bfb9a7005e45b4a45460f58a9380508493e0e3643565907a33` |

The installed banner names `sculpt-26.10-2-gc0cc72e` and the private core names `sculpt-26.10-39-g2ee0252 <local changes>`. Comparing the two committed trees under `repos/base` and `repos/base-sel4` produced no tracked changes. The private build included the modified header. Version stamping and build flags can change archive hashes on a later rebuild.

## Later

- Compare the same deployed browser binary on the same set of pages, including repeated navigation and replacement of the browser PD.
- Check core RAM and capability headroom with the complete desktop. The per-VM cost is eager and affects each VM space, including core.
- Package a selected layout through the normal source archive recipe before publishing a reproducible image.
