---
Title: An intern guide to measuring and optimizing Sculpt from boot to pixels
Ticket: GENODE-014
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/os/src/server/cached_fs_rom/main.cc
      Note: Transfer and seal boundary
    - Path: repo://ttmp/2026/12/17/GENODE-010--integrated-browsing-and-service-recovery/scripts/10-serial/serial_db.py
      Note: Event format
ExternalSources: []
Summary: Measure boot, mapping, SMP, rendering and runtime costs with the Sculpt reference image.
LastUpdated: 2026-12-18T14:00:57.47671019-05:00
WhatFor: ""
WhenToUse: ""
---

# An intern guide to measuring and optimizing Sculpt from boot to pixels

## Your first result

Start with a question that has an observable answer. In our second reference boot, 27.193 seconds elapsed between the AHCI port scan and Chromium’s startup message. How many of those seconds coincided with the file service loading executable data? How much CPU time did the virtual machine consume in that interval? Answer both questions before changing the implementation. A slow file operation can include work in the filesystem, memory manager and kernel, all running on the same virtual processor.

The desktop presents Folio, a document application, beside a web browser. JavaScript services store state, provide notifications, publish metrics and evaluate requests. Our goal is to shorten the time until both windows display their first content and to keep subsequent interactions responsive. The first milestone is a reproducible attribution of boot time. The last milestone is an improvement that survives a fair comparison, preserves both applications and has a documented cost.

This guide covers the x86-64 PC deployment in the prepared Linux lab, KVM, QEMU q35, seL4 and Genode’s Sculpt desktop, the lab’s 8 GiB memfd-backed guest, and one or two virtual CPUs. The interactive default is two. The data contract covers the local SQLite recordings produced by GENODE-010 with elapsed microseconds and cumulative host and KVM samples. Older serial-only captures support event analysis alone. The guide distinguishes current behavior from planned experiments. You can reproduce the calculations on the local recordings without building a guest.

## 1. Follow the boot before touching a compiler

The Linux host schedules QEMU threads. KVM runs guest instructions on the physical processor. When execution leaves the guest, the host kernel can handle an exit itself or request help from QEMU. A virtual CPU can also be runnable and waiting for Linux to schedule it. These conditions contribute differently to elapsed time.

Inside the machine, the bootloader starts seL4. The kernel gives its initial user-space program access to memory and kernel objects. That program is Genode core. Core converts untyped memory into typed objects, manages protection domains and supplies foundational services. Init creates components from a configuration. Sculpt’s manager constructs and updates the runtime deployment.

```text
Linux scheduler            QEMU process
       |                    | vCPU threads, disk, serial
       +------------------> KVM
                            |
                 guest CPU execution
                            |
                       seL4 kernel
                            |
                  Genode core -> init
                            |
                 Sculpt runtime manager
             +--------------+-------------+
          drivers       depot_rom     applications
             |              |             |
           disk -> filesystem -> ROM -> browser
                                     -> Folio
                                     -> JS services
```

A *protection domain* is the resource and address-space boundary in this discussion. A *capability* grants access to an object. A *dataspace* is an object representing memory that clients may map. A *session* represents a relationship with a service. A component obtains authority to use a service through routes in its parent’s configuration. A ROM session gives a client access to read-only data such as an executable. A Report session carries a producer’s update to a service. These concepts recur in both the boot path and application design.

Read these files relative to the lab source root, `/home/manuel/code/others/sculpt-lab/source`.

| Path | Look for |
|---|---|
| repos/gems/sculpt/deploy/desktop | browser, panel and their connections |
| repos/gems/sculpt/option/js_services | Report and ROM routes, provider policy |
| repos/gems/sculpt/option/sculpt | depot_rom, initial resources and managed limits |
| repos/gems/src/app/sculpt_manager/deploy.h | Deploy::reset and manage_resource_requests |
| repos/base-sel4/src/core/include/initial_untyped_pool.h | initial conversion into kernel objects |
| repos/base-sel4/lib/mk/spec/x86_64/kernel-sel4-pc.mk | CMake inputs and post-generation configuration edits |

### An application request

Suppose a user saves a title in Folio. The panel publishes a request. The bus exposes the request as ROM to js_store. That process can access recall_fs. It publishes new state and the panel consumes the changed ROM. A browser offer follows its own route and the user can review it in Folio. Timing publication alone cannot measure persistence or visual confirmation.

```text
panel         js_bus          js_store        recall_fs
  | Report       |               |                |
  |------------->| ROM update    |                |
  |              |-------------->| write          |
  |              |               |--------------->|
  |              |               |<---------------|
  |              |<--------------| state report   |
  |<-------------| ROM update    |                |
  | render, refresh, display                      |
```

The diagram describes logical ordering. Establish the precise durability point by checking the storage implementation before calling a confirmation durable. For the later latency experiment, add a monotonic request number at the caller and carry it into the state and presentation events. Repeated titles are legal and cannot be used as identifiers. Store identifiers and sizes only.

## 2. Reproduce a known run

The research repository is `~/code/wesen/2026-12-15--genode-falkon-sel4`. Ticket paths are relative to its ttmp tree. The active build tree contains experimental sources and objects beyond the pinned submodule. Use the prepared tree for these steps. The CSV and aggregate receipts are portable. Raw browsing traces remain local.

```sh
cd ~/code/wesen/2026-12-15--genode-falkon-sel4
old=$(realpath ttmp/2026/12/17/GENODE-010--*)
obs=$(realpath ttmp/2026/12/18/GENODE-013--*)
work=$(realpath ttmp/2026/12/18/GENODE-014--*)
db="$old/sources/local/serial/budget02.db"
sqlite3 -readonly "$db" 'select * from milestones'
cd ~/code/others/sculpt-lab/source
sha256sum --quiet -c ../desk-budget.img.sha256
```

The last command compares the staged depot against a recorded manifest. To verify what is on a newly packed image, the packer uses `tool/check-sculpt-image` to read the disk back before comparing manifests. The boot archive is a separate input. Save its hash too. Check free storage before a pack because this procedure creates a temporary volume and extracted depot. Keep the reference image unchanged.

In a tmux shell, run one headless guest at a time. Choose an unused run name. The recorder uses a snapshot and terminates after both markers or its watchdog. Its watchdog protects the host against stuck trials. A timeout is an incomplete observation.

```sh
python3 -B "$old/scripts/10-serial/profile.py" trialA \
    --memfd --cpus 2 --image ../desk-budget.img
```

For interactive use, run `./try-web` from the lab directory. Visit http://127.0.0.1:8713 for the local dashboard. See GENODE-013’s playbook if the server is stopped. Use Compare for outcomes, Overview for gaps and Events for the actual lines. A hidden failure is a serious experimental error. Retain a row for every run.

| Milestone | budget01 | budget02 | Meaning |
|---|---:|---:|---|
| init | 7.042 s | 8.300 s | core reports assignment to init |
| storage_scan | 14.755 s | 14.602 s | AHCI port scan message |
| browser_start | 41.778 s | 41.795 s | host emits startup message |
| folio_frame | 49.994 s | 49.775 s | first Folio frame marker |
| browser_frame | 51.357 s | 51.625 s | first browser content marker |

The completion time for the pair is the later frame. A missing marker means we cannot compute paired completion. The page may still be loading at this point. For interaction tests, use the fixed local test origin from GENODE-009. A live site introduces changing content and network delays.

## 3. Reconstruct the build graph

There are two native application hosts, a separate service executable and two distinct V8 configurations. A binary’s name is insufficient evidence of its origin. Resolve an input by verifying its complete SHA-256 digest against the manifest, then inspect that build’s commands and available unstripped objects.

```text
Genode make -> native service main.o + V8 monolith -> js_service
Genode make -> graphical host main.o + Blink inputs -> blink_window
                         browser response file
   Chromium objects + custom host + observer + allocator
                                  -> web_browser
seL4 CMake + Genode edits -> kernel.elf.strip
Genode make + probe patches -> core archive -> boot image
```

The browser response file lives in GENODE-010 under `sources/local/observed/browser.rsp`. Its 5,548 entries include 5,449 inputs from the Chromium portion of a source-built Qt WebEngine tree. The final deployment is Qt-free. The underlying compilation choices still constrain object compatibility. Read GENODE-010’s `scripts/07-layout/link.sh` before linking anything.

- `repos/base/mk/global.mk` supplies a default of -O2. The private core uses -O2 -g0. The kernel command ends in -O2 even though an earlier option says -O3.
- `repos/gems/experiments/js_services/src/app/js_service/target.mk` links the standalone monolith. Its host main.o is -O2. The V8 build in `build/native-v8/out` uses -O3, V8_LITE_MODE and V8_JITLESS. The service main.cc requests single-threaded execution.
- Browser V8’s API object uses -O3. Its compilation includes Sparkplug, Maglev and TurboFan. Sampled Blink and networking objects use -O2. The private compiler in `build/headless-lab/early/compile.py` appends -O1 and -g0 for selected integration files.
- The graphical host in `depot/lab/bin/x86_64/blink_window/local.build/app/blink_window/main.o` has an -O2 producer record. This observation covers the host translation unit.

Use `readelf --debug-dump=info` to inspect DW_AT_producer when available. Use `ninja -C <output> -t commands <target>` for generated commands. A stripped file may lack producer records. Report the difference between generated flags, compile-unit evidence, link membership and runtime behavior. A source directory containing an unused build is a common cause of incorrect claims.

## 4. Assign costs to an interval

### Recording API

GENODE-010’s `scripts/10-serial/profile.py` starts QEMU, opens its monitor socket, negotiates QMP capabilities and calls `query-stats` for KVM virtual CPU counters. Its sampler reads Linux process, thread, pressure and cgroup accounting. The serial reader in `serial_db.py` assigns elapsed host microseconds to each received line. The tables below are the interfaces to reuse.

| Source | Fields | Semantics |
|---|---|---|
| events | id, us, component, line, mark | serial arrival order and elapsed time |
| metrics | event_id, key, value | parsed integer or identifier fields |
| milestones | mark, id, seconds | first occurrence, rounded display time |
| host | us, guest_s, user_s, system_s, minflt, majflt | cumulative QEMU accounting |
| pressure | us, cpu_us, io_us, memory_us, backup_us | cumulative Linux pressure and service CPU |
| kvm | us, cpu, exits, pf_taken, io_exits, mmio_exits, tlb_flush | cumulative counters by QEMU device path |

Use raw event times for interval arithmetic. The recorder already subtracts guest time from the user field. Do not subtract it twice. Pressure is host-wide. An absent backup counter is unknown. CPU consumption divided by elapsed time gives average CPU equivalents and can exceed one. A waiting-time counter aggregated over live threads can drop when a thread exits.

```text
start = first storage_scan timestamp
stop  = first browser_start timestamp
for each cumulative counter series:
    take samples inside the closed interval
    split per-vCPU series by QEMU object path
    require two distinct sample times
    reject a delta across a reset or missing value
    delta = last value - first value
    rate  = delta / (last time - first time)
    report both sample times alongside the rate
```

Use the full series of complete, common KVM snapshots for the device share. Different object paths can describe the same number of guest CPUs across independent runs. Never join different recordings by the numeric suffix alone. Missing or interrupted series belong in the report with an unavailable result. Use the existing events database instead of adding a new timestamp protocol. Sampling more frequently would increase monitoring overhead. The current cadence resolves broad boot intervals. Guest event pairs supply the finer boundaries.

For budget02, the first and last host samples in this interval are at 15.041040 and 41.120975 seconds. Guest CPU time increased from 15.84 to 40.31 seconds. Thus 24.47 / 26.079935 gives 0.938 guest CPU equivalents. The near-contemporaneous KVM samples give 12,908,315 and 371,071 exits. The larger share is 97.21%. This is evidence of asymmetric exit counts. It cannot tell us which guest thread was running or how long a particular exit took.

### The comparison protocol

Compare A then B and reverse the order for a second pair. This is the smallest paired schedule in which both variants occur first and last. It exposes order effects. With two pairs, report observations without claiming statistical significance. Retain actual values and paired differences. Repeat if direction changes or competing load differs. Record image, manifest, CPU count, backend, memory, workload, termination and backup activity. Exclude concurrent builds from the timed interval. Do not alter a user’s backup process to improve a result.

An earlier change to memfd cut init from 36.670 to 8.680 seconds in a quiet pair. CPU count and the 8 GiB budget stayed fixed. Reusing memfd in both arms prevents that effect from being misattributed to a compiler or kernel change.

## 5. Instrument a cache fill

A file session uses shared memory to exchange packets. The service fills its own dataspace from those packets and seals it before exposing it as ROM. Read `repos/os/src/server/cached_fs_rom/main.cc` in the following order.

1. `Main::handle_session_create` checks the donation, derives a path and searches the cache. A miss opens the file and obtains its size. A sealed entry can immediately supply a session. An unsealed entry may already have a transfer.
2. `Cached_rom` owns an attached RAM dataspace. Construction can consume quota before a transfer begins. A transfer measurement alone excludes that cost.
3. `Transfer::_alloc_packet` limits a read to the smaller of the file size and half the available bulk buffer. The configured connection size is 4 MiB. The actual packet length is authoritative.
4. `Transfer::_submit_next_packet` submits the current offset. `Transfer::process_packet` consumes a reply, copies the bytes, performs cache maintenance and advances the offset. It seals the data on completion.
5. `Main::handle_packets` retires completed transfers. Pending session requests can then resume. An end event belongs before destruction, while the size and count are still available.

```text
caller       cached_fs_rom       filesystem       core
  | open           |                   |             |
  |--------------->| allocate and attach ------------>|
  |                |<--------------------------------|
  |                | begin(id, bytes)  |             |
  |                |---- read -------->|             |
  |                |<--- packet -------|             |
  |                | copy, advance, repeat           |
  |                | seal, end(id, packets, bytes)   |
  |<-- session ----|                   |             |
```

Use a monotonically increasing transfer ID local to the server lifetime. File handles may be reused. Analyze a single server lifetime per run and verify that its ID sequence does not restart. Restart tests will need a generation in the key. Limit instrumentation to large files that exceed a single transfer packet, or select the two executable sizes from the verified manifest. This avoids logging every small ROM and keeps filenames and page data out of the trace. Count accepted bytes and replies inside the existing packet loop. Keep the original ownership guard and seek checks. Never publish successful throughput for an incomplete or inconsistent transfer.

```text
on start after packet allocation:
    emit PERF rom=begin transfer=N bytes=B
on accepted packet:
    replies += 1
    copied += accepted_length
on completion after sealing:
    emit PERF rom=end transfer=N copied=C packets=P
```

The existing serial parser recognizes the key/value pairs. Query events by component and marker. For each paired interval clip its endpoints to the phase under analysis. Sort starts, extend a current interval over overlapping spans and add its length when a gap begins. The union divided by phase duration measures coverage. A file can be active while an unrelated component works. Coverage is an upper bound on how much of this interval could disappear if only those in-flight transfers became instantaneous and all other scheduling stayed fixed.

For a concrete example, two transfers active from 20 to 26 seconds and from 24 to 30 seconds cover 10 seconds, although their durations sum to 12. If a 203,114,448-byte executable requires at least 97 replies, eliminating one microsecond per reply saves only 97 microseconds at that lower bound. A claim of seconds saved must explain the additional cost per reply or changes in memory behavior.

## 6. Mapping, quota and communication experiments

The core’s `Vm_space::_map_frame` copies a page capability into an available slot and records its association with a virtual address. A recoverable failure can flush mappings and retry. The separate page table path calls seL4 and then inserts an entry into the registry. The GENODE-013 patch distinguishes a kernel refusal from a registry allocation failure. Three previous failures occurred in the registry at address 0x17c00000. That result belongs to depot_rom on those attempts.

The current desktop starts the service with 416 MiB and 464 capabilities. The measured working set was about 388 MiB. Reserving the prior 24 MiB of headroom plus that working set motivated the RAM value. The capability value comes from the managed limit. Update the generated option and the manager’s reset path together. Use GENODE-013’s isolated build rather than editing every Sculpt profile. The reference still logs six capability-related flushes per run.

Test whether increasing metadata headroom reduces repeated mapping work. First count flushes by domain and reason from the existing events. Then change a single allocation limit and measure both saved time and peak quota consumption. Raising all limits at once would obscure the responsible mechanism. For a cache change, compare the same unmodified workload, retain sealing, and verify that repeated ROM sessions receive the same contents. For a packet-size change use actual lengths and report how the larger shared buffer changes the server and filesystem budgets. Larger buffers do not eliminate the final copy.

## 7. SMP, CPU features and kernel boundaries

Use the same image for one and two CPUs via the recorder’s --cpus argument. An SMP kernel can execute with one detected CPU. Confirm the actual count in the serial log, then compare total guest CPU, exit distribution, ROM spans, first frames and any mapping failures. A lower exit count on the second CPU does not establish that it was idle. A faster one-CPU result would justify investigating cross-CPU coordination without changing the interactive default.

For a candidate kernel experiment inspect the generated `gen_config/kernel/gen_config.h` as well as CMakeCache.txt. The PC recipe explicitly rewrites the FS and GS base selection from instructions to model-specific registers. The FS base participates in thread-local storage. The x86 implementation in `include/arch/x86/arch/machine.h` has separate instruction and MSR paths. A CPU with the instruction feature may permit a controlled comparison. This changes user-level access to the base registers. Verify CPU feature exposure, trap handling, thread-local storage and context switching before considering adoption. Counted exits alone do not identify MSR access. A simpler first test holds the kernel constant and varies only CPU count.

A private kernel build must preserve the original SMP and Genode-specific settings. Compare generated headers, confirm which binary enters the boot directory and record its digest. Treat a kernel that reaches only init as unqualified. Follow with both frames, service requests, restart and an interactive check. Keep the original image available.

## 8. Rendering and response time

The Chromium host uses a DevToolsVideoConsumer to capture the page surface. The native view supplies a presentation callback. In the wb04 snapshot under `build/headless-lab/early/wb04-snapshot/repos/gems/experiments/web_browser`, read `gn/browser.cc` and `src/app/web_browser/main.cc` together. The callback receives a source pointer, width, height, stride in bytes and a top row. The top offset allows a toolbar to occupy its own rows.

The destination is a mapped framebuffer. Every call must preserve the existing size, overflow, stride, top offset and lifetime checks. A full 1024 by 932 BGRA content update writes 3,817,472 bytes. A frame marker proves that an application reported a frame. It supplies no direct display scan-out latency.

Start by counting source bytes and copied bytes for fixed input sequences. The simplest implementation copies every valid row. A candidate alternative compares each row to the current destination, copies changed rows and refreshes a rectangle covering the changed region. Reading framebuffer memory can be expensive. Measure the additional reads and the cost for full scrolling as well as a one-line edit. If destination reads are unsuitable, use compositor damage metadata when available. A shadow copy consumes another frame of RAM and needs explicit invalidation.

```text
validate dimensions and mapped extent
if first frame or destination changed:
    copy all rows and refresh all
else:
    find each changed row using the source stride
    copy changed rows, remembering first and last
    refresh the inclusive dirty range if nonempty
```

Verify byte equality against a full copy after every update. Include a padded source stride, a nonzero toolbar offset, no change, the last row, disjoint changes and a remapped framebuffer. A host microbenchmark measures memory behavior on the host alone. Require a guest interaction trace before enabling a new default.

## 9. V8 and compiler qualification

The service build is intentionally JITless. Changing -O2 to -O3 changes native code generation for the unit being compiled. It will not turn the service interpreter into a just-in-time compiler. A JS runtime experiment needs a different library and matching host definitions.

- Measure cold startup, first request, repeated calls, live heap after collection, total protection-domain RAM and capability counts. Use a deterministic script with a result that can be independently checked. Measure a service round trip separately from the inner loop.
- For a JIT experiment, inspect the platform page allocator, code permissions, instruction-cache maintenance and code reclamation. Test the required permission transition in a private guest component. Keep writable and executable phases separate. Verify the engine actually compiles and executes a test function. A define in an object file is insufficient evidence.
- For native optimization, start with an identified translation unit. Compare identical sources and input data at the existing level and one alternative. Record compiler version, final flags, binary size, run order and measurements. Preserve the cross-target ABI. A different architecture target requires checking guest instruction support.
- ThinLTO requires compatible compiler and linker support across the selected objects. Profile-guided optimization needs an instrumented run, persisted profiles and a rebuild with matching sources. Reserve a separate validation workload to avoid training exclusively on the timing test. The current mixed archive build makes a full switch a larger experiment than an isolated recompile.

The least expensive valid outcome may be to keep the current engine configuration. A JIT can increase setup cost and memory consumption for short-lived services. Make each decision against the workload it serves.

## 10. Implementation sequence and acceptance

| Change | Where | Evidence to keep |
|---|---|---|
| Compiler and image audit | GENODE-014/scripts | Manifest matches, producer strings, generated flags |
| Phase accounting | GENODE-014/scripts using GENODE-010 SQLite | Exact endpoints, rates, incomplete trials |
| ROM probe | Private cached_fs_rom plus boot staging hook | Build log, ID pairs, bytes, packet counts, union |
| CPU and resource experiment | Recorder and isolated test image | Reversed pairs, unchanged runtime manifest |
| Presentation experiment | Host test of the callback’s row contract, then guest | Pixel comparison, bytes, elapsed time |
| Engine qualification | Matching V8 library, service host and target tests | Correct script result, memory and latency |

The live observatory already serves local captures. Reuse its Events view to inspect PERF records. Add a new panel only after a stable metric has helped diagnose a real run. Store scripts and compact results under this ticket. Keep generated trees, image files and raw traces outside Git. A changed executable must be reflected in the digest comparison. For a probe in a boot module, the runtime depot manifest should remain identical.

A candidate may become the default only after it completes the same workload, leaves the expected output intact, and shows a repeatable benefit that outweighs measured costs. Report failures alongside successes. A correct negative result closes a hypothesis. It does not establish that another subsystem is responsible.

### Later

- Physical-machine timings need a different clock and device baseline because KVM counters disappear.
- Kernel instruction sampling needs host trace permissions and image symbols beyond the current recorder.
- GPU acceleration requires a driver and graphics integration study separate from the software presentation experiment.
- Multi-process Chromium needs its own communication and lifetime design. Changing it would invalidate the single-process controls used here.
