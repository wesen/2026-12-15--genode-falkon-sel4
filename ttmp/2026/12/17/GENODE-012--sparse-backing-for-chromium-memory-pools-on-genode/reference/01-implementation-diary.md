---
Title: Implementation diary
Ticket: GENODE-012
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "OS accounting, allocator counters and native pool experiments."
LastUpdated: 2026-12-17T17:44:43.407524524-05:00
WhatFor: "Record decisions and reproduce each guest."
WhenToUse: "Review the code and measured tradeoffs."
---

# Implementation diary

## Step 1: Separate V8 heap use from the 512 MiB operating-system allocation

I compared the address-space layout, the Genode PD accounting and the allocators inside both graphical components. The same physical allocation appears in Web and Folio. A browser process on the start page also reports a very small main JavaScript heap. Both measurements are accurate for their own counters.

### Prompt Context

**User prompt (verbatim)**

> do you know what is taking so much heap for the browser processes? is that something we can sample at the OS level?

> if we remove the posix memory alocation, would this allow us to avod the 512 MB straight up overhead, and stay closer to the V8 heap requirements?

**Assistant interpretation** — Verify how Genode backs the reservation, what Chromium consumes within it and which POSIX interfaces remain.

**Inferred user intent** — Reduce genuine physical costs without removing the browser's address-space invariants.

**Commit (code)** — `3d10fcc` for the aligned control and `34684a5` for the first native pool backend.

### What I did

- Added a [symbol inventory](../scripts/01-imports.py), ran it against `desk-heap.img.sha256` and correlated the results with [the main heap trace](../../GENODE-006--blink-in-a-native-genode-window/sources/10-desktop.txt). Wrote the [measurement and implementation guide](../design-doc/01-measuring-and-backing-partitionalloc-on-sel4.md).

### Why

- A V8 heap figure cannot explain a Chromium protection domain's total. Library paths also need checking because cproc and genodelabs both publish a libc.

### What worked

- Captured 8 MiB regular occupancy for the browser and 18 MiB for the panel. The corresponding regular-pool reservation and adjacent BRP pool were backed in one 512 MiB RAM dataspace in each PD. Live V8 use in the sampled isolates was 1.43 MiB and 4.12 MiB respectively.

### What didn't work

- The same image did not accept pointer input. Its PS/2 component requested extra memory after the core mapping budget changed. A follow-up boot used the same 41 binary files and a larger PS/2 quota.

### What I learned

- The guest uses Genode's FreeBSD-derived libc for threads, memory mappings, time and descriptors. Which system services it can actually use still depends on its routes.

### What was tricky to build

- Used a manifest-matched library before intersecting ELF exports and undefined dynamic symbols. Kept asynchronous manager counters separate from the allocation ledger.

### What warrants a second pair of eyes

- The `GetHeapStatistics` measurement includes one isolate only. A live RAM dataspace is an expense to the PD even when Chromium has yet to assign the corresponding superpage.

### What should be done in the future

- Keep the aligned executable for comparison and try the native layer independently before linking Web and Folio.

### Code review instructions

- Inspect [the verified imports](../sources/libc-imports.txt) and compare the two browser clients and the V8 service. Review the OS replay at each marker before comparing totals.

### Technical details

- From the prepared source tree run `build/venv/bin/python3 -B <ticket>/scripts/01-imports.py ../desk-heap.img.sha256` against its original depot, or rebuild that exact baseline. Web has 618 unique dynamic imports. The routed libc exports 294 of them.

## Step 2: Give the regular PartitionAlloc pool sparse Genode backing

The earlier OS trace recorded a 536,870,912-byte allocation in each graphical process. I implemented a native region-map backend that preserves this address geometry while requesting each 2 MiB backing dataspace only when the first system page inside it becomes accessible. A private seL4 guest exercised the backend independently of Chromium. The guest label `browser` selects the existing diagnostic core tracer. The workload is a C++ test built from source with no browser engine.

The reservation left the component's PD use unchanged at 712,704 bytes. The RM service received 4,259,840 bytes of quota and 516 caps including session costs. I verified the 50 MiB workload, read faults on guard pages, partial and whole decommit, two independent resource denials, release and a second initialization. The [test design](../scripts/02-region-map/README.md) and [measured checkpoints](../scripts/02-region-map/trace.txt) retain the evidence and boundaries.

### Prompt Context

**User prompt (verbatim)** — See [GENODE-005 Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Keep the existing Chromium allocation layout and measure the cost of native sparse backing on seL4. Separate reservation, actual PD dataspace allocation, region-map quota and commit.

**Inferred user intent** — Make multiple independent graphical processes practical on a smaller machine, with evidence that releasing memory and protecting guard intervals still work.

**Commit (code)** — `34684a56a18d2a83457570211ba2bd427716416e` — “Back the Genode Chromium pool with guarded pages in a managed region”.

### What I did

- Examined `repos/base/include/rm_session/connection.h`, `region_map/client.h`, `pd_session/client.h` and `repos/base/src/core/region_map_component.cc`. Matched the system page, partition page and superpage sizes against the checked-out PA constants and `PartitionBucket::InitializeSuperPage`.
- Implemented `init_chromium_pool` and the C entry points `genode_pa_reserve`, `genode_pa_set`, `genode_pa_zero` and `genode_pa_release` in `repos/gems/experiments/blink/pool/{pool.h,pool.cc}`. A managed region map and its outer `Attached_dataspace` are prepared before Chromium starts. The in-pool calls use non-expanding PD and RM clients, fixed storage and a Genode mutex. An exception boundary keeps C++ exceptions on the Genode side.
- Built a [private test component](../scripts/02-region-map/src/test/region_pool/main.cc) using [build.sh](../scripts/02-region-map/build.sh), two Make jobs and tmux server `sculpt-lab`. The 26 MiB private build lives in `sources/local/region-map`. It reuses the project kernel, init and loader and stages the [GENODE-006 diagnostic core](../../GENODE-006--blink-in-a-native-genode-window/scripts/10-ram-dataspaces/ram-core.inc) at final link. QEMU used KVM, 800 MiB guest RAM and a component with 64 MiB and 2,048 caps.
- Ran incremental calibration, a separate-translation-unit smoke build, a guard and rollback probe, then the 30–50 MiB workload. The final log is `sources/local/pool-stress02.log` from session `svcpoolstress02`. [check.py](../scripts/02-region-map/check.py) replays GENODE-006 core events at each PD checkpoint and validates the evidence.

### Why

- A single 512 MiB RAM dataspace makes the full amount physical immediately. One managed map provides the contiguous logical reservation, including inaccessible holes. Reserving `2 × 512 MiB − 4 KiB` guarantees enough room to align inward from any 4 KiB-aligned start.
- Genode detaches a complete attachment. Attaching long spans would require removing and reinstalling unaffected neighboring pages on a partial shrink. I used one 4 KiB attachment per accessible page backed by one 2 MiB dataspace per occupied superpage. An existing `Bit_array` records 131,072 pages in 16 KiB.
- A default upgrading connection could wait on the parent for more resources while PA holds its own lock. I measured the region-map metadata cost first, transferred quota during initialization and tested ordinary denial paths under both kinds of pressure.

### What worked

- The first calibration in `pool-cal01.log` required extra donations of 24,576 bytes and 7 caps for 512 attachments, 65,536 and 12 for 765, then 172,032 and 25 for 1,536. The guest reused one physical dataspace to isolate this cost. With 4 MiB extra and 512 caps it eventually reached `OUT_OF_CAPS` after 30,321 contiguous 4 KiB attachments, equivalent to 118.44 MiB of dense address coverage. Only the initial 1,536 pages in this capacity test were faulted in.
- In `pool-small03.log` the standard Genode build compiled `pool.o` independently. `nm -uC` showed `memset` and no direct undefined `malloc`, `mmap` or `operator new` dependency. The 765-page workload used two 2 MiB objects and 5,001,216 PD bytes. Full decommit reduced PD use to 724,992 bytes.
- `pool-guards03.log` verified five actual guard reads and nine live superpage dataspaces for an 18 MiB contiguous workload. `pool-stress02.log` lines 472, 514 and 556 measured 15, 20 and 25 live superpage dataspaces with PD use of 33,128,448, 43,921,408 and 54,710,272 bytes. The guest read back all 12,625 page tags and checked 175 guard-page read faults. Removing the upper ten superpages retained the neighboring tag and reduced PD use to 33,140,736. All 25 backing objects were eventually freed.
- The PD denial test held 58,744,832 bytes temporarily to force failure while crossing into a new superpage. A tag on the preceding page survived and an adjacent hole faulted again. The temporary pressure allocation makes the whole-log peak inappropriate for the 50 MiB workload.
- An independent RM test used 30,318 aliases in the unused alignment padding to exhaust metadata, then made room for partial progress. Core sequence numbers 612 and 613 recorded allocation and immediate free of the second superpage after mapping failed. Application use stayed at 2,859,008 bytes and 31 caps. The earlier page remained intact and a read confirmed that the new neighboring mapping had disappeared. The same request succeeded once the aliases were removed.
- The final run contained `Region pool PASS` and `Run script execution successful.` with no mapping-cache warning. Five deliberately damaged logs were rejected, covering the fault count, RDS sequence continuity, a renamed checkpoint, a guest error and a missing run-tool completion marker.

### What didn't work

- The first smoke build with `scripts/02-region-map/build.sh` failed with `fatal error: pool.h: No such file or directory` in `sources/local/pool-small01.log`. The nested target needed the repository path derived from `$(BASE_DIR)/../gems/experiments/blink/pool`.
- `pool-small02.log` reached `Pool begin` and then `Error: Test execution timed out`. The initial state used a namespace-scope mutex. This component can enter `Component::construct` before static constructors run. I moved the state to a function-local static initialized on first use. `pool-small03.log` then reached the release checkpoint and passed.
- `pool-guards01.log` printed `Error: ill-attempt to dissolve unmanaged signal context`. The test manually dissolved a handler that `Genode::Signal_handler::~Signal_handler` already dissolves in `repos/base/include/base/signal.h:468`. The test now clears the region's handler and lets the C++ owner perform the one dissolution. The next run passed without the diagnostic.

### What I learned

- Transferring quota lowers a PD's limit without making every donated byte into a recorded application dataspace. At the 50 MiB checkpoint the component reported 54,710,272 used bytes. Core reported 53,899,264 live dataspace bytes, including ordinary runtime allocations. The sum belonging to the 25 physical backings was 52,428,800 bytes. Of that amount 51,712,000 bytes were accessible at the checkpoint.
- A 512 MiB virtual reservation does not establish that 512 MiB of individual attachments fit within the RM donation. Contiguous metadata capacity and practical guard-layout coverage are separate measurements.

### What was tricky to build

- The bitmap records the state preceding a mapping request until all page attachments succeed. A failure walks only the successful prefix and detaches pages whose bits were clear on entry. The same information identifies unused backing to free. This avoids a heap-allocated transaction log while PA may hold a lock.
- A read of an intentionally inaccessible page blocks the faulting thread. The test installs a separate Genode entrypoint to verify the fault address and type before temporarily mapping one page. The dense trial detaches that page as soon as the blocked read completes. Only the test translation unit includes `pool.cc` to access this map. Production exports no observer interface.

### What warrants a second pair of eyes

- The successful guard checks are read-fault tests. The code requests writable, non-executable mappings. The probe does not execute code from the pool.
- Verify that the Chromium caller coordinates all access to ranges that it decommits. The Genode mutex protects the backend's mapping records. It cannot guard arbitrary application loads.
- The first complete release restored the RAM limit with a residual 12,288 bytes and three used capabilities above the initial reading. The cap limit was lower by two. Reinitialization and a second release reproduced the same final readings. The probe does not attribute the residual to a named subsystem.

### What should be done in the future

- Repeat the measurements in the integrated Folio and network browser processes. Compare equivalent visual checkpoints, including public page navigation. Measure startup and navigation time before making any performance claim.
- Reconsider quota sizing if the integrated workload approaches the measured attachment limit or creates substantially more guard intervals.

### Code review instructions

- Read `Pool::enable`, `Pool::disable` and `Pool::free_unused` in the [pinned source](../../../../../../genode/repos/gems/experiments/blink/pool/pool.cc#L86). Follow with the two denial tests in [exercise](../scripts/02-region-map/src/test/region_pool/main.cc#L131).
- Run the [reproduction commands](../scripts/02-region-map/README.md#reproduce) in the prepared Genode checkout. To inspect the recorded run from this ticket, execute `python3 -B scripts/02-region-map/check.py sources/local/pool-stress02.log` and compare the output to `scripts/02-region-map/trace.txt`.

### Technical details

- The initial production profile covers one 512 MiB regular PA pool on x86-64 with 4 KiB system pages. `genode_pa_zero` acts on whole 2 MiB superpages. Partial `set(...,0)` explicitly zeroes retained subranges before detach. Whole-superpage disposal returns the physical backing to core, which clears new dataspaces before reuse.
- Peak dense layout per superpage uses index 1 for metadata and indices 4 through 507 for payload. The seven inaccessible indices are 0, 2, 3 and 508 through 511. The test excludes optional PA bitmap arrangements.
- The private diagnostic archive's SHA-256 was `1cfeb6c6f33f7d797741e49b3e5ad03d0ebe6b23c930556254f93f9a1548c79c`. The checked test executable's SHA-256 was `49d35071f3223ae751e7674822c4896170998e611b3d06bb99584208ea3ae755`. The original `pool-stress02.log` SHA-256 is recorded in `trace.txt`.
