---
Title: Measuring and backing PartitionAlloc on seL4
Ticket: GENODE-012
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "How to measure and back the fixed x86-64 Chromium pools on seL4."
LastUpdated: 2026-12-17T17:44:41.68520411-05:00
WhatFor: "Explain Genode region maps, occupancy and verification."
WhenToUse: "Read before changing PartitionAlloc or the Genode host."
---

# Measuring and backing PartitionAlloc on seL4

A protection domain (PD) is the unit to which Genode charges a component's RAM and capabilities. The browser in the paired desktop is one PD. Folio is another. The console, store, monitor and notification service each own a separate JavaScript runtime. The question in this ticket concerns the difference between the cost of a graphical runtime and the cost of one of those headless services.

A comparison of the component reports revealed a repeatable step of 536,870,912 bytes in each graphical client. Understanding it requires three observations. We need the virtual memory layout chosen by Chromium, the memory objects Genode actually allocates, and the counters the allocators maintain for their clients. A single process total cannot answer all three questions.

## Domain and goals

The first supported experiment is x86-64 Sculpt on seL4, using a 4 KiB system page, the two adjacent 256 MiB Chromium PartitionAlloc pools in this port and the 2 MiB PartitionAlloc superpage. The inputs to the new memory operations come from PartitionAlloc itself. They are the original pool reservation, page-aligned accessibility transitions, allocator releases in superpage multiples and final teardown. No public web API directly requests such operations. Web content can affect allocation pressure, so sizes, alignment, address containment and all resource failures still matter at the interface to Genode.

We will keep the 512 MiB logical capacity and the same aligned base required by Chromium. The experiment tests whether physical RAM consumption can track the portions in use. It does not change the V8 heap limit, merge browsing and application PDs, or change the memory permissions of executable V8 code. Use the same input sequence on the aligned and sparse builds. Keep program identity and image identity as separate results.

## From the application to seL4

```text
Linux host runs QEMU with hardware virtualization
    seL4 guest
      Genode core
        PD accounts, physical RAM dataspaces, region maps
      Sculpt runtime
        browser                         panel (Folio)
        Chromium Content                trusted Blink document
        Blink and V8                    Blink and V8
        PartitionAlloc                  PartitionAlloc
        Genode libc, VFS                Genode libc, VFS
           |                               |
           +---- each owns a separate address space
      depot_rom                         four js_service instances
      shared ROM storage                standalone V8, no Blink
```

Genode implements its own operating-system-facing libc functions and uses code from FreeBSD for much of the standard library. GNU readelf can identify dependencies in the exact files delivered to the guest. [The import inventory](../sources/libc-imports.txt) checks the hashes in the disk readback manifest and selects the libc supplied by each application's package. Two publishers provide a file named `libc.lib.so`. Looking at its name alone is insufficient.

| What the application calls | Implementation in the prepared source tree |
|---|---|
| `mmap` and `munmap` | `depot/cproc/src/libc/2026-10-27-a/src/lib/libc/file_operations.cc` |
| Thread creation and waiting | The same libc directory's `pthread_create.cc` and `pthread.cc` |
| File descriptors and the configured filesystem | `fds.cc`, `file_operations.cc` and the VFS in each application configuration |
| Network events and sockets | `poll.cc`, `kqueue.cc` and `socket_operations.cc` with the browser's `/socket` mount backed by lwIP |
| System time | `time.cc` with the RTC and timer services available to the component |

The standalone service imports memory mapping and pthread interfaces. Its imported symbol list differs from the browser's. An import does not establish that the function ran. In particular, the browser's import of `fork` cannot tell us how the independent renderer was launched. The [browser configuration](../../../../../../genode/repos/gems/experiments/web_browser/raw/web_browser.config) mounts the network and files it can access. Its [desktop deployment](../../../../../../genode/repos/gems/sculpt/deploy/desktop) assigns the relevant capabilities. Folio has no NIC session even though its executable imports some socket functions.

## Which bytes are we counting?

1. **Assigned RAM and used RAM.** A quota limits the component's use of resources. The manager reads the current used amount. The account includes bookkeeping and can include other charges beyond individually allocated dataspaces. The asynchronous report can lag the latest allocation.
2. **Live RAM dataspaces.** Genode core allocates physical backing and clears it in `repos/base/src/core/ram_dataspace_factory.cc`. A successful allocation charges the full page-rounded size before a client writes a byte. Count each success and subtract only verified releases. This yields a balance of physical memory objects owned by that PD. It excludes ROM storage in a separate server.
3. **Assigned pool space.** In `base/allocator/partition_allocator/src/partition_alloc/address_pool_manager.cc`, `GetPoolUsedSuperPages` copies the bitmap of reserved superpages. Multiply the set-bit count by `kSuperPageSize` for each pool. A nonempty superpage may contain gaps, metadata and guard regions. A completely unassigned superpage still has physical backing in the original port.
4. **Blink's managed allocations.** `WTF::Partitions::TotalSizeOfCommittedPages()` and `TotalActiveBytes()` query Blink's partition roots. Review `third_party/blink/renderer/platform/wtf/allocator/partitions.cc`. These counters do not cover every native library in a browser.
5. **V8's main isolate.** `v8::Isolate::GetHeapStatistics` provides total heap bytes, bytes in use and externally accounted memory. This is one isolate. A snapshot includes objects that a future garbage collection may reclaim. We do not force collection. It is incorrect to add all of these counters together. They describe overlapping domains.

## Baseline observations

The diagnostic image `desk-heap.img` has SHA-256 `e28a2af320bb886f10b148f5611d3d7bb0aec3d77f2b599b8101da77e5053a5f`. It uses a 256 MiB seL4 mapping capacity per address space in the tested core. That mapping capacity is independent of the 512 MiB physical allocation under study. The diagnostic retains the earlier Chromium compilation ABI. It does not certify the independent GN build.

| Quantity, MiB | Web on local start page | Folio at first state dispatch |
|---|---:|---:|
| Same Sculpt report, used RAM | 681.55 | 627.54 |
| Physical bytes in a single pool-sized dataspace | 512.00 | 512.00 |
| Regular pool superpages assigned | 8.00 | 18.00 |
| Backup-reference-pointer pool superpages assigned | 0.00 | 0.00 |
| Blink committed | 1.61 | 2.91 |
| Blink active | 0.50 | 1.61 |
| Main V8 isolate heap capacity at sample | 2.50 | 5.38 |
| Main V8 isolate heap used | 1.43 | 4.12 |

The inspector observed one large allocation in each PD, at event 283 for the browser and event 183 for Folio. [The OS-level account](../../GENODE-006--blink-in-a-native-genode-window/sources/10-desktop.txt) includes the remaining dataspaces. The browser's `DidFinishLoad` callback ran on its main renderer thread. The panel sampled its initial paint and the next state callback. The manager report came later. Samples come from one boot and are not synchronized to one instruction.

If each touched superpage needed a full 2 MiB backing object and everything else held constant, the estimate would be 681.55 − 512 + 8 = 177.55 MiB for Web and 627.54 − 512 + 18 = 133.54 MiB for Folio. These figures omit new region-map metadata and possible differences in usage over time. The direct test must compare physical allocations, successful navigation and actual output.

## A native implementation

The unit of protection and the unit of physical allocation can differ. Chromium changes the permissions of individual 4 KiB system pages inside a superpage. Allocating each of those pages as a separate RAM dataspace would require one capability for each live page. In the 50 MiB control that would be 12,625 capabilities, more than the 10,000 currently assigned to the entire browser. One dataspace per 2 MiB superpage requires 25 data capabilities for the same layout.

A single 2 MiB attachment is simpler, but Genode detaches the complete attachment. Revoking a guard page or the end of a slot span would disturb adjacent memory still in use. [The pool implementation](../../../../../../genode/repos/gems/experiments/blink/pool/pool.cc) therefore combines one backing object per occupied superpage with one region-map entry for each accessible system page. The managed region's dataspace is attached to the process once. The memory manager maps individual portions of each backing object inside it when Chromium explicitly requests access.

```text
       process address space
       |<------- 2 × 512 MiB − 4 KiB managed attachment ------->|
       | padding |<-- aligned 512 MiB core pools --->| unused   |
                 | regular 256 MiB | BRP 256 MiB    |
                 |
                 +------- one 2 MiB superpage ------+
                 | hole | data | ... | data | hole  |
                           |            |
                       offset A     offset B
                           |            |
                     one RAM dataspace for this superpage
```

The outer attachment is page-aligned. The most padding needed for a 512 MiB aligned interior is 512 MiB minus one page, hence the size in the diagram. The backup-reference-pointer pool is the second logical half expected by this build. The bitmap for the two halves requires 131,072 bits, or 16 KiB. Bounded storage avoids asking a general-purpose allocator for metadata inside an allocation operation.

### Calling convention

Start in [pool.h](../../../../../../genode/repos/gems/experiments/blink/pool/pool.h). The application constructs the native region during component startup, while a Genode environment is available. The Chromium compilation disables C++ exceptions. A C interface keeps Genode types and exceptions inside the component. The ABI uses 64-bit unsigned long addresses and lengths on this target.

| Call | Work for this experiment |
|---|---|
| `init_chromium_pool(env)` | Create the RM session, pre-fund its bookkeeping, attach the managed dataspace and calculate the aligned base. |
| `genode_pa_reserve(length)` | Claim the existing window for the single anonymous, inaccessible core-pool reservation. |
| `genode_pa_set(address, length, accessible)` | Attach the requested pages for read/write access or clear and detach them when access is revoked. |
| `genode_pa_zero(address, length)` | Drop complete aligned superpages. No write ever traverses a guard hole. |
| `genode_pa_release(address, length)` | Release the whole pool and destroy its session and attachment. |

For non-reservation calls the C interface distinguishes unrelated addresses from operations within the region. The existing Genode port handles unrelated mappings, especially V8 code and file-backed memory. Chromium's fallible setter reports an unsuccessful commit to its caller. The mandatory setter uses the existing PartitionAlloc check. The hook belongs in the [Genode page allocator patch](../../../../../../genode/repos/gems/experiments/blink/patches/base/allocator/partition_allocator/src/partition_alloc/page_allocator_internals_posix.h.patch). Changing libc globally would affect every memory mapping and would need an independent contract for shared objects, files and executable pages.

```text
on page access request in the owned pool
    take the native lock
    validate alignment and interval containment
    for each requested page not previously present
        obtain its superpage's backing if absent
        attach one system page at the requested offset, writable and non-executable
        if a resource is denied
            detach only pages newly attached during this request
            release backing objects with no earlier users
            report the failed commit to PartitionAlloc
    mark the interval present
    release the lock

on access removal
    clear each still-present page before detaching a partial superpage
    remove its bitmap bit
    free each backing object whose last attachment disappeared
```

The simpler alternative of clearing bytes when the page becomes accessible introduces a window during which a new mapping contains old contents. Clearing a partially retained page before detach avoids that window. A complete superpage release can drop its RAM object directly because Genode clears fresh allocations. The guard test deliberately faults on unmapped holes and resolves those faults in its test observer. The real application installs no such fault handler. Attaching memory on a first write would otherwise make an accidental guard access indistinguishable from legitimate demand.

### What the native test establishes

See [the replay commands](../scripts/02-region-map/README.md) and [checked run](../scripts/02-region-map/trace.txt). The test label `browser` selects the same core trace filter. This particular binary is a small native workload. Mapping its empty managed region transferred 4,259,840 bytes of RAM quota and 516 capabilities including session startup. The PD usage reading stayed at 712,704 bytes across the reservation. A transfer of quota reduces what the PD can spend elsewhere and must be tracked separately.

| Committed backing | PD used bytes, including test runtime |
|---:|---:|
| 30 MiB | 33,128,448 |
| 40 MiB | 43,921,408 |
| 50 MiB | 54,710,272 |
| Reduced to 30 MiB | 33,140,736 |
| All data withdrawn | 761,856 |

The layout contained 25 superpages at maximum extent. Each enclosed 505 accessible pages and seven deliberate holes. The guest checked data on 12,625 pages and observed all 175 guard reads fault. Separate pressure cases denied a RAM allocation and an attachment after part of a request had succeeded. The trace shows which object was returned. A subsequent access test established that the earlier neighbor retained its value and the attempted extension was absent.

The measured session grant ran out after 30,321 dense page attachments in one trial, about 118 MiB of accessible memory. This is a real limit of this first implementation and is much less than the address capacity. Increasing a fixed grant is possible if the measurements justify it. Asking the parent for resources while holding a Chromium allocator lock can block the entire allocation path. Measure larger page loads before committing to either policy. Map entry overhead, seL4 selector pressure and extra RPCs per commit remain possible performance costs.

## Integration and review sequence

1. Read the code in `partition_address_space.cc` and `page_allocator.cc` in the prepared Chromium tree. Confirm the reservation size and alignment, the page tag and use of the two access setters. Compare with the aligned control in source commit `3d10fcc`.
2. Run `GENODE-006/scripts/06-allocator.py --sparse` with the prepared compilers. Require the four native C symbols in both objects. This tests both object configurations. A successful compile cannot establish which object wins the final link.
3. Link Web and Folio, verify the expected symbols and deployment hashes, and audit the disk independently. Keep the existing four headless service executables, VFS configuration, input sequence, kernel and sampling points constant.
4. Boot with the same display size. Read the local start page, use the controlled HTTP document, visit a public document and interact with Folio. Check real screenshots, keyboard events and service state after each operation. A blank or crashed browser with a lower RAM total fails the experiment.
5. Run the OS trace replay and compare corresponding events. Require the two original 512 MiB dataspaces to disappear, check the new 2 MiB objects and RM charges, and compare actual browser and panel RAM with the control. Include the timing of any startup retry and quantify any lost work. Compare V8 in-use measurements separately.

## Later

- Other architectures need explicit page size and ABI validation.
- Full-scale RM growth needs a measured plan for the session's metadata and the time spent in many small attaches.
- Executable allocation, other POSIX calls and independent renderer quotas have different owners and tests.
