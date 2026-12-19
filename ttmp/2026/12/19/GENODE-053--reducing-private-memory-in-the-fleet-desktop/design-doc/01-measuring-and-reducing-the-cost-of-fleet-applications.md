---
Title: Measuring and reducing the cost of Fleet applications
Ticket: GENODE-053
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/src/app/blink_window/main.cc
      Note: Window lifetime and rendering
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/js_services/src/app/js_service/main.cc
      Note: Worker startup and V8 state
    - Path: repo://ttmp/2026/12/19/GENODE-049--profiling-fleet-applications-with-the-sqlite-observability-console/scripts/01-replay.py
      Note: Two CPU replay
    - Path: repo://ttmp/2026/12/19/GENODE-052--native-sparse-backing-for-v8-code-ranges-in-blink-on-genode/sources/first-pass-report.md
      Note: First-pass measurements
ExternalSources: []
Summary: A measurement and implementation guide to six memory investigations.
LastUpdated: 2026-12-19T17:34:50.615699069-05:00
WhatFor: Reduce private allocation without combining application processes.
WhenToUse: Profiling and improving the base-hw Fleet desktop.
---

# Measuring and reducing the cost of Fleet applications

## 1. Start with a decision

Suppose we want to add a calculator to the desktop. The calculator needs a small amount of JavaScript state and a few dozen DOM elements. In our current system launching it as an independent application could also initialize a service runtime, load internationalization tables twice, start a renderer, construct two heaps and allocate an entire window surface. The number of lines in the calculator tells us little about those operations.

Your assignment is to determine what an additional application costs, explain each material cost that remains, and remove unnecessary private allocations while retaining process isolation. This guide describes one investigation with six related parts. Read the evidence model first. You will use the same definitions in every experiment.

### Supported workload and success criteria

Use the x86-64 Genode base-hw build in QEMU with KVM, two virtual CPUs and the existing 12 GiB guest configuration. This is a guest memory experiment. It makes no claims about seL4, physical hardware or battery life. Run the scripted six-window desktop and the two headless services, using the fixture transport and local sample data. Record independently the normal boot, diagnostic boot and modified release. Use the same service configuration, order of launches, input actions and hold intervals unless the individual test explicitly varies one of them.

The existing release supplies the reference behavior. Relay reaches the app-ready state. Desktop Notes accepts key and pointer input and persists the edit. Tasks can stop and start in a new epoch. Other children stay alive. There are six graphical processes and eight workers at the full checkpoint. We retain these boundaries because one app should be able to exit without granting it access to another app's mutable state.

The earlier targets of 8–12 MiB per worker and 40–55 MiB per view are hypotheses. A configuration below these values can still waste RAM. A higher result needs a ledger naming the underlying storage, the owner, the lifetime and the evidence. An unresolved charge stays visible as a residual. Stop claiming savings where supporting measurements end. A change is useful when a repeatable decrease in actual charges survives functional tests and has an acceptable cost in latency, CPU work and capabilities.

## 2. Read the system from the outside inward

Genode applications receive references called capabilities to the services they may use. A protection domain (PD) supplies an address space and resource account. A dataspace is a memory object. An attachment maps a byte interval of a dataspace into an address space. A component can attach a shared object without paying for another copy of the object's contents. It may still need metadata and page tables.

Sculpt starts the desktop environment. Atlas hosts window management. Fleet is the supervisor inside this environment. Its policy builds a configuration for an inner init component that starts the application children. A worker runs application logic in a V8 isolate, an independent JavaScript runtime with its own heap. The visible document runs inside a separate Blink process with its own V8. A context supplies the global environment inside an isolate. A service can be headless and run with no corresponding view.

```text
QEMU using KVM
  Genode base-hw and core
    Sculpt runtime
      cached_fs_rom       file content and client sessions
      Atlas               shell and window management
      Fleet               lifecycle and reports
        js_service        Relay logic
        blink_window      Relay HTML, CSS, JavaScript, pixels
        ...               five more application pairs
        js_service        indexer
        js_service        credential vault
```

The last fourteen children form the Fleet total. A reduction at one child that transfers the same charge to the ROM server is a redistribution. Inspect the server and host measurements alongside Fleet before making claims about total physical consumption. A QEMU resident page can survive the release of guest memory. The host process also includes virtual hardware and emulator state.

### Locate the code

Paths starting with `repos/` are relative to the Genode source checkout at `/home/manuel/code/others/sculpt-lab/source`. Ticket paths are relative to the research repository at `/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4`. The Blink and standalone V8 trees under build are prepared source outputs. Keep the authoritative changes under version control and retain the generation step for any altered build input.

| Responsibility | Source and entry point |
| --- | --- |
| Deployment rules | `repos/gems/experiments/workspace/studio/fleet/policy.js`, component generation and routes |
| Service runtime | `repos/gems/experiments/js_services/src/app/js_service/main.cc`, Services::Engine, Main and Libc::Component::construct |
| Standalone engine input | `build/native-v8/chromium/v8/src/init/icu_util.cc`, InitializeICU |
| Renderer host | `repos/gems/experiments/blink/src/app/blink_window/main.cc`, window setup, raster and presentation |
| HTML and JS | `repos/gems/experiments/blink/renderer/document.cc`, document initialization and evaluation |
| Native memory | `repos/gems/experiments/blink/pool/pool.cc` and `pool/code_range.h`, pool grants and sparse code transitions |
| System allocator | `repos/libports/src/lib/libc/libc_mem_alloc.cc`, Mem_alloc_impl::alloc, free and Dataspace_pool::expand |
| Mappings | `repos/libports/src/lib/libc/file_operations.cc` and `fs.cc`, mmap, munmap and Fs::mmap |
| Image layout | `repos/base/src/ld/genode_dyn.ld`, segment declarations and section placement |
| Dynamic loader | `repos/base/src/lib/ldso/include/file.h`, segment attachment and private allocation |
| Content server | `repos/os/src/server/cached_fs_rom/main.cc`, Cached_rom and Session_component |
| Guest recorder | GENODE-010/scripts/10-serial, profile.py and fleet_db.py |
| Reproducible workload | GENODE-049/scripts/01-replay.py, setup, inputs and finish |
| Browser interface | GENODE-013/scripts/console, server.py, allocations.py and allocations.tsx |
| Earlier stack trace | GENODE-051/scripts/08-symbolize.py and GENODE-052/scripts/17-export-stacks.py |

## 3. Establish the accounting rules

A child can reserve 64 MiB of addresses, receive 512 KiB of RAM to support the pages it enables, and report 200 KiB of code in use. These values describe one allocation at successive levels. Adding them yields a meaningless result. Similarly, adding a count of heap objects to the RAM pool that contains them counts the objects twice.

| Quantity | Source | Interpretation |
| --- | --- | --- |
| Reserved | Address ranges in the VM allocator | Virtual capacity |
| Backed | Live RAM dataspace grants | Storage supplied to a component |
| Mapped | Successful attachments less detachments | Accessible address intervals, possibly repeated |
| Logical live | Allocator or V8 counters at an instant | Client payload at this level of abstraction |
| Requested | Sum of successful allocation sizes over an interval | Traffic, even for objects since released |
| Charged | PD stats or inner init report | RAM debited to the child at this checkpoint |
| Resident | Host sampler | QEMU process pages present on the host |

Take the full checkpoint of sparse52 as an example. The six windows used 469.012 MiB. The workers used 254.789 MiB. Their sum is 723.801 MiB. The workers fall into two groups that differ by just 140 KiB. The private window buffers contain 16.663 MiB of pixels. The file mapping trace in a separate diagnostic boot totals 102.594 MiB. The first two figures are additive, the pixel count describes a subset and the last figure comes from a different experiment.

```sql
SELECT c.binary, count(*) AS children,
       sum(c.used_bytes) / 1048576.0 AS charged_mib,
       sum(c.used_caps) AS capabilities
FROM fleet_samples s JOIN fleet_children c ON c.sample = s.id
WHERE s.label = 'full'
GROUP BY c.binary;
```

Use the recording name, child name and launch epoch as a lifetime key. Tasks at epoch 4 and Tasks at epoch 9 are different instances. A per-process identifier for a RAM object always carries its owning lifetime. A shared ROM object instead needs its server identity and creation lifetime. Preserve integer bytes in SQLite and round only at presentation.

## 4. Investigation one. Find the worker baseline

Begin at the earliest entry point in the service. The dynamic loader and some libc initialization have already completed at that point. The first reading bounds their combined cost. Then sample on either side of each operation. The native calls `env.pd().stats().ram.used.value` and `env.pd().stats().caps.used.value` give the live account at the measurement point. Use a separate call to `isolate->GetHeapStatistics(&stats)` when an isolate exists. Record used_heap_size, total_heap_size, total_physical_size and external_memory. These are V8's accounting categories. Comparing total_physical_size with PD charge is useful, but subtracting it as an independent grant is unjustified.

```text
sample entry, before constructing application state
enter libc, sample again
create platform, sample platform
initialize ICU, sample internationalization
initialize V8 and ArrayBuffer allocator, sample engine
create isolate, sample isolate and heap
create the first context, sample context and heap
compile and run the service program, sample program and heap
allow application setup, compare with first parent report
```

For a minimal control use a Genode C++ component with the same service role and no engine. Add a libc-only control, then an isolate without application code. A staged probe inside the same worker is simpler and provides the marginal cost of later operations without changing the binary layout. It cannot by itself distinguish the loader from early runtime startup, which is why the small controls matter. Report differences in binary size, linkage and activity between controls.

Check the actual file-backed ICU branch. It allocates an array as large as the file and fills it using fread. The process keeps the pointer for its lifetime. Blink's mapped-file implementation already has a shared path. Try supplying immutable ROM data directly to the existing ICU API in the standalone process. Keep the mapping live until the last ICU use. Verify the mapped size, alignment, initialization status, internationalized formatting and cold startup. Compare the worker's charge before and after, and account for any cost moved to the provider.

## 5. Investigation two. Remove private executable copies

ELF sections group related content. Load segments instruct the loader how to map it. The existing linker places the exception unwinding tables after the parent capability slot in the writable segment. The loader allocates private RAM for that entire segment. In our ordinary release the large table alone occupies 10,431,644 bytes per view and 842,200 per worker. The earlier relocation scan found no dynamic writes targeting it.

Changing every executable in the OS would make a failure difficult to localize. First use a program-specific linker script derived from the actual Genode script through LD_SCRIPT_DYN. Move .eh_frame and .gcc_except_table into the read-only segment ahead of the writable boundary. Preserve the registration symbol, trailing zero, header mapping and the parent capability at the beginning of writable memory. Keep .data.rel.ro private until its relocation targets have been examined independently.

```text
before   RO [instructions | constants | header]
         RW [root capability | unwind | exceptions | data]
after    RO [instructions | constants | header | unwind | exceptions]
         RW [root capability | data]
```

Compare readelf -lW, -SW and -rW before and after. Check that the table lies wholly inside the intended segment. Exercise native exceptions with destructors and a throw across a library boundary. Check construction of the JS service, opening every window, input, stopping Tasks and relaunch. Use measured PD changes for the result. The estimated 66.2 MiB is the sum of section sizes and excludes other alignment effects. Disabling exception handling everywhere would change behavior and leave many unwind tables generated by separate flags.

## 6. Investigation three. Observe ownership and lifetime

Use the existing SQLite recorder. It already tracks events, component launches, Fleet sample boundaries and host samples. Add derived tables or views in the same database so that the existing time navigation and epoch selection continue to work. The instrumented operations should use numeric fields and stable names. Avoid addresses, contents of files, document text and application messages. Record code offsets only in the existing private diagnostic stream when a symbolized stack is needed.

The smallest useful event is a successful operation with an owner, time, kind, size and identity. A simple counter per successful allocation is enough to measure volume, but it cannot tell what remains. Pair each successful grant with a release and each attachment with its detachment. Assign a process-local sequence number to distinguish a reused slot. Give shared objects a server-local identifier. The cross-process join is the reference to that server object. Client virtual addresses are meaningless as global identities.

```text
server creates object R1, bytes S  ----> one backing object
client A attaches R1 at offset 0   ----> reference count 1
client B attaches R1 at offset 0   ----> reference count 2
client A detaches                 ----> B can still use R1
server releases R1                ----> count backing as gone
```

Treat an unobserved release separately from a verified live object. Explicitly distinguish observed free, process teardown, capture still open and unknown origin. A missing event can make a lifetime incomplete. Validate record counts and sequences before drawing a retained-memory graph. Record a separate coverage field for each source. The debugger may see native grants while missing allocations performed by the loader, or see the client's request while missing the server's object identity.

```text
for event in recording order:
    lifetime = launch_for(event.child, event.time)
    if grant: create object under owning lifetime
    if attach: add reference to known provider object
    if detach: end this mapping only
    if release: end the grant and close its interval
at checkpoint:
    select active child epochs from this report
    sum unique grant identities by owner
    compare each subtotal with the matching PD charge
    show unmatched bytes and incomplete records
```

A practical first UI should show per-owner totals, a matrix of processes and resources, and the lifetime of a selected grant. Reuse the React flame graph's existing call tree with weights restricted to verified live allocations at the selected time. The earlier cumulative mode remains useful for allocation activity. Use the Tap store for aggregate data and explanatory panels. Limit detailed stack storage to the local recorder and published sanitized exports. A new telemetry daemon would repeat the work already done in the SQLite recorder.

## 7. Investigation four. Distinguish shared resources from private copies

For a concrete example, follow icudtl.dat through both hosts. The service passes a pathname to V8. Blink opens a mapped file. The libc shared branch uses a dataspace supplied by the VFS. The same contents can be supplied by separate service instances. First inspect the package paths and ROM routes. Then compare the ROM provider object identifiers, attachment sizes and consumer-side allocations.

The previous six clients requested 61.336 MiB of ICU file mappings. That is compatible with six attachments of one object. FreeType requested another 32.297 MiB during font discovery. Skia requested 7.578 MiB. Repeated scans can be expensive even when every input byte is shared. Compare mapping size, peak simultaneous references, live references at the first frame and time spent before presentation. Count decoded buffers separately.

- If several clients share one provider object already, keep the current route.
- If identical immutable files have separate providers, route them to the same read-only object and compare provider charges.
- If clients copy an already shared input, use a lifetime-safe mapped input in that consumer.
- A dedicated font service is justified only by evidence of material repeated processing or decoded storage. Font enumeration, glyph selection and text rendering must still work.

## 8. Investigation five. Identify capacity retained by libc and native pools

The libc small-object allocator uses slabs. Its backing allocator maintains free ranges in larger dataspaces. Anonymous mmap asks for a range and clears it. Returning that range can permit reuse while leaving a whole dataspace charged to the client. Chromium's fixed PartitionAlloc pool works differently. It allocates RAM in 512 KiB units for these windows and attaches individual pages as needed. Freeing a page permits return of the backing unit only once all relevant pages are gone.

Record bytes requested, successfully allocated, still active, peak active, and capacity retained by the backing allocator. Mark nested operations so a call to mmap cannot be added again to the allocator that implements it. Cover the dedicated V8 page path as well as malloc, calloc, realloc, free and aligned allocation. When realloc moves storage, end the old interval only after the successful operation. Use low-level probes that do not allocate from the path being inspected.

A direct reclamation test should take a baseline, create an identifiable anonymous mapping, touch the pages, release it and request the same size again. Compare the PD reading after release with the earlier baseline. If a subsequent allocation fits without a new grant, this is reuse. If the child returns close to the original baseline, look for a matching release event. Confirm that released information cannot appear in a new anonymous range and that allocations outside the test stay intact.

For a native alternative, use the existing RAM and region-map interfaces for a precisely defined class of whole mappings or shrink an existing pool's backing unit. Compare unused capacity and new capability consumption jointly. General replacement of libc would affect all consumers of C and C++ allocation APIs. A narrow change to the path that causes a measured cost is easier to verify.

## 9. Investigation six. Measure documents and presentation

An empty view still initializes the platform, runtime, fonts and graphics state. Measure that fixed cost before interpreting the application's content. Use the same viewport and package routes for the empty document and a real application. Record a first frame, later frames, stabilized idle state, document teardown and process stop.

The view owns a private surface when the Studio path constructs the raster. A four-byte pixel at 800 by 768 requires 2,457,600 bytes for a single surface. Relay uses 1,440 by 900, or 5,184,000 bytes. The six private buffers therefore account for 17,472,000 bytes. An equivalent GUI-side surface is a separate allocation. Count both only if both are actually present in the chosen population.

```text
existing    Blink paint -> private raster -> GUI pixels -> refresh
trial       Blink paint ------------------> GUI pixels -> refresh
```

Direct painting eliminates one buffer and one copy if the renderer can safely update the destination. Check the buffer format, stride and lifetime on reconfiguration. The compositor may read pixels before a refresh, producing partially painted frames. Test pointer movement, typing, scrolling and window movement. Preserve the private path if a direct path tears. Compare byte savings against observed behavior.

Use the existing deep52 parser capture to identify allocation triggers. Relay required twenty 512 KiB chunks while a parser frame was on the stack. This establishes the first user of each chunk. Detailed attribution to live strings, DOM nodes, layout, graphics caches and JS objects requires measurements inside those subsystems. Collect heap snapshots or counters before and after explicit diagnostic garbage collection and compare with idle behavior. Explicit collection changes the workload and belongs in a separately labeled trial.

## 10. Practical work sequence and review

The first step is to reproduce a baseline using the existing fixture. All paths below assume a prepared source tree, Genode toolchain and the existing app deployment. A source-only public checkout also permits the offline analysis of the published captures. Run long jobs in a named tmux session. Keep images, temporary ELF files, raw serial logs and private SQLite recordings in ignored local directories. Do not place them in shared memory.

```bash
cd /home/manuel/code/others/sculpt-lab/source
lab=/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4
tickets=$lab/ttmp/2026/12/19
prior=$(echo "$tickets"/GENODE-052--*/scripts)
python3 -B "$prior/13-verify.py"
python3 -B "$prior/21-writable-elf.py"
bash "$prior/20-allocator-imports.sh"
```

The first command computes the message-level totals from exported files. The latter two inspect the binaries currently staged for deployment. Hash the inputs before changing anything. Use copies of the verified disk for experimental packages. Verify every replaced file by reading it back from the guest filesystem. Use the existing GENODE-049 replay through the stop and relaunch sequence. The script expects an unused recording name and operator socket. Its hold-stop option makes stopped and relaunched samples comparable.

| Change under test | Paired measurement | Evidence that would change the decision |
| --- | --- | --- |
| Smaller worker | Same stages before and after shared inputs | PD reduction offset by provider growth |
| ELF section movement | Program headers, PD deltas and exception behavior | Relocation writes or failing unwind |
| Object profiler | Counts, lifetimes, known duplicate attachments | Missing grants or impossible negative balance |
| Resource mapping | Same file, same server, same object lifetime | Existing sharing or format regressions |
| Allocation policy | Reuse, peak backing, retained capacity, caps | More bookkeeping than the RAM saved |
| Direct paint | Buffer charges, input latency and images | Visible partial frames or corrupted pixels |

The last experiment is a clean combined build without the extra diagnostic allocations. Compare the new release against release52, and use diagnostic comparisons only to explain changes. Compare full, held and repeat. Report host pressure, execution time and range across available runs. Where there is only one run, report it as an observation and avoid tail latency claims. If a performance comparison would affect adoption, repeat it in alternating order to expose drift.

### Review checklist

- Check source revisions, ordinary executable digests and explicit variations.
- Ensure the counter definition is visible next to each chart and no byte is assigned to two owners.
- Verify that the stopped worker and view disappear together and that the new epoch starts with fresh measurements.
- Retain failed experiments, their diagnostics and the reason for each adopted change in the ticket diary.
- Track residuals explicitly. A smaller application is still unexplained if a large fixed allocation remains unnamed.

### Later

- Validate results on other kernels and physical machines after establishing the two-CPU base-hw comparison.
- Consider sharing mutable runtime infrastructure only with a separate isolation analysis.
- Investigate general font caching across hosts only if measured processing and retention justify it.
