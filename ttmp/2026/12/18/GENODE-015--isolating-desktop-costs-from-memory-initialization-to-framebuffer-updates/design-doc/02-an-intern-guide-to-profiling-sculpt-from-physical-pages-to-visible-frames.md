---
Title: An intern guide to profiling Sculpt from physical pages to visible frames
Ticket: GENODE-015
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-010--integrated-browsing-and-service-recovery/scripts/10-serial/profile.py
      Note: QMP and host sampler
    - Path: repo://ttmp/2026/12/17/GENODE-010--integrated-browsing-and-service-recovery/scripts/10-serial/schema.sql
      Note: SQLite schema
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/scripts/damage.h
      Note: Changed row interval
    - Path: repo://ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/scripts/00-browser-inputs.py
      Note: Thin archive inventory
    - Path: repo://ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/sources/browser-inputs.tsv
      Note: Build tree dependency paths
ExternalSources: []
Summary: Practical guide to the desktop architecture, APIs, clock domains and six experiments.
LastUpdated: 2026-12-18T15:01:34.763825547-05:00
WhatFor: ""
WhenToUse: ""
---

# An intern guide to profiling Sculpt from physical pages to visible frames

## 1. What the experiment does

You will measure how an x86-64 virtual machine starts a desktop with two graphical programs and several JavaScript services. The first program uses Chromium to show a web page. The other is Folio, a local application that displays saved pages and service state. Each program draws into a Genode GUI session. Neither program needs a running Qt library. The browser still depends on object files that an earlier QtWebEngine build produced. Distinguish this link-time dependency from the dependencies loaded by the guest.

Our initial question is why an optimized seL4 image takes about twenty seconds to produce both application frames while a base-hw image using the same application manifest takes about eleven. The comparison identifies a difference between two deployments. It takes a series of more specific experiments to identify the work responsible. Your first contribution should be a measurement another engineer can reproduce and falsify.

This guide covers the prepared PC checkout, its two kernel configurations, the launcher's disk images and the existing recorder's SQLite captures. It does not estimate boot time on physical hardware. The guest receives two virtual CPUs and 8192 MiB of memory because these are the development defaults. Keep the Q35 machine, KVM acceleration, host CPU passthrough, memfd RAM backend, VGA geometry, disk interface and user-mode e1000 network fixed unless a test explicitly varies one.

### The layers you will encounter

```text
Linux host
  QEMU process                 recorder
    vCPU threads ---- KVM       | serial + QMP
    RAM mapping ----- memfd     | /proc + counters
           |                    v
           |                 SQLite
=========== guest boundary =============
 firmware -> GRUB -> Bender -> kernel
               |                 |
      base-hw with core    seL4 + user core
               +--------+--------+
                        |
                       init
                        |
             Sculpt manager + drivers
                 /      |       \
          file system   GUI     network
              |          ^         |
          cached ROM     |         |
              +------> browser <---+
              +------> Folio
              +------> JS services
```

The diagram shows dependencies. The runtime starts multiple components concurrently. The two kernel branches are alternatives selected when building the disk. QEMU emulates the machine and uses Linux KVM to run guest instructions on the processor. A VM exit is a transition to the host from guest execution. A guest kernel call can execute without leaving the VM. Treat host exits, guest system calls and Genode RPCs as separate counts.

In base-hw, the kernel and Genode core share a privileged address space. In the seL4 build, core starts as a user task with authority over the resources handed to it by the kernel. On both platforms a protection domain is an isolated address space with a set of capabilities. A capability identifies an object and conveys permission to use it. The kernel interprets the handle relative to the caller. A file server can transfer a dataspace capability to a client without sending the file bytes in an RPC message.

Genode init creates and routes child components. The Sculpt manager maintains the desktop and starts its runtime. A session is the relationship a client opens with a service. It can consume RAM quota and capability quota before the client makes its first request. A dataspace represents memory. A region map attaches a dataspace to a virtual address range. Access to a mapped byte may still trigger a page fault. The resource assignment printed at init, a virtual reservation, a mapped region and resident physical memory answer four different questions.

## 2. Locate the running program

Start in the prepared source checkout. The research repository contains the tickets, the instrumenting scripts and compact evidence. The lab holds the generated images and large build state. A fresh Git checkout alone does not contain the cross compiler, prepared depots or disk images.

```bash
cd ~/code/others/sculpt-lab/source
root=~/code/wesen/2026-12-15--genode-falkon-sel4
days=$root/ttmp/2026/12
rec=$(realpath "$days"/17/GENODE-010--*/scripts/10-serial)
old=$(realpath "$days"/18/GENODE-014--*/scripts)
here=$(realpath "$days"/18/GENODE-015--*)
cmp ../desk-hw.img.sha256 ../desk-budget.img.sha256
```

The manifest comparison establishes equality of the 41 selected runtime files. The boot modules are separate. Check the kernel configuration, executable hash and overlay backing chain before combining two results. A package depot is a directory of versioned sources, headers, binaries, assets and descriptions. Open depot/lab/pkg/desk_browser/local/archives to see the package dependencies and runtime for the declaration used by Sculpt. The application lives in depot/lab/bin/x86_64/web_browser/local/web_browser.

The file scripts/00-browser-inputs.py expands the response file used by the observed link. Its inventory in sources/browser-inputs.tsv lists 4,345 objects and 1,104 thin archives directly under the QtWebEngine object tree. A thin archive is an index into other object files. Following those references yields 12,717 distinct object paths including direct objects. A link with section garbage collection can discard unused sections, so the inventory cannot measure bytes executed. Deleting the old build tree would remove inputs still used for rebuilding the desktop.

### Choose the correct image

- **desk-hw.img** is the development image and the default of try-web and profile.py.
- **desk-budget.img** is the seL4 reference with the original CPU accounting clock.
- **desk-clock-budget.qcow2** carries the experimental clock. Check its base before comparing it with a control overlay.
- **desk-grow14.qcow2** also changes the maximum capability budget. It cannot establish the effect of the clock alone.
- **desk-observed.img** contains high-volume trace output. Its timing includes that output.

The normal launch uses disposable writes. Use tmux for experiments and unique capture names. From the prepared source directory in a tmux shell, the following starts a headless reference run and reports its phase timings. Choose a fresh name for every invocation.

```bash
python3 -B "$rec/profile.py" intro_hw --memfd \
    --image ../desk-hw.img
python3 -B "$old/phases.py" intro_hw
```

Read GENODE-010/scripts/03-boot.sh to see the QEMU arguments. GENODE-010/scripts/10-serial/profile.py launches QEMU, starts a sampler and passes serial bytes to serial_db.py. Its default headless stop condition requires both first-frame markers. Use the existing early stop mode for a memory-only study. A standalone kernel benchmark must supply its own finish condition because it never opens a browser.

## 3. Read a trace before changing code

```text
launch
  + loader
  + initial quota to init
  + storage scan
  |  + overlapping ROM requests
  |  + store, console, notices and monitor start
  |  + Folio reports frame
  + browser start
  + browser content frame
  + user navigation -> HTTP response -> later frame
```

A marker is a point in time. A span is an interval with an agreed start and end. First-frame readiness for the pair is the later of the two frame timestamps. Neither timestamp proves that a user can already interact. In primary14a, the first browser frame appeared at 11.102 s, only 0.471 s after the browser startup marker at 10.631 s. Most elapsed time therefore precedes that marker. It may include delivery of the browser itself.

Use Python's sqlite3 module to open a completed database read-only. The path is under the GENODE-010 ticket at sources/local/serial. The following statements use its actual schema.

```sql
SELECT mark, seconds FROM milestones ORDER BY id;
SELECT id, us, line FROM events
 WHERE line LIKE '%PERF span=retype%' ORDER BY id;
SELECT us, guest_s, runqueue_s, minflt, rss
 FROM host ORDER BY us;
SELECT us, cpu, exits, pf_taken, pf_fixed
 FROM kvm ORDER BY us, cpu;
```

Host timestamps use microseconds from launch. The host sampler normally waits one second between observations. A half-second operation may have no sample inside it. Record the times bounding each delta and the uncertainty. Per-vCPU KVM counters are cumulative. Subtract consecutive samples for the same vCPU before summing. A missing counter is unknown. Guest TSC readings use ticks. Subtract readings from the same clock and check CPU affinity and frequency before converting units. Never subtract a host timestamp from a guest TSC reading.

```text
for each event in arrival order:
    key = (run, component, operation, instance)
    on begin: remember start[key]
    on end with a matching start:
        record interval and remove start[key]
keep unmatched observations as incomplete
sort completed intervals by begin
merge overlapping intervals for elapsed coverage
also report the sum for cumulative work
```

For example, intervals from 3 to 6 s and 5 to 8 s contribute six seconds of cumulative duration and five seconds of coverage. Neither value alone measures time blocked on a dependency. Use a control that changes a single dependency and verify the effect on the endpoint.

## 4. Memory initialization

In seL4 an untyped capability authorizes creating objects from a physical range. Genode subdivides ranges so later allocators can request smaller objects. Read repos/base-sel4/src/core/include/initial_untyped_pool.h at the call to seL4_Untyped_Retype. It obtains a destination CNode, an offset in the capability array and a count. The size argument for an untyped child is the base-two logarithm of the size in bytes. A value of 12 therefore describes 4096 bytes. The existing loop limits requests to a 256-page span. Count actual returned objects, because the final batch of a range may be smaller.

```text
Genode core, initial untyped pool
  | seL4_Untyped_Retype
  v
decodeUntypedInvocation
  | checks type, slots and available range
  v
invokeUntyped_Retype
  + optional resetUntypedCap
  |     + nonempty ordinary memory -> clearMemory
  + update parent free index
  + createNewObjects
        + createObject -> child capability
        + insert capability into destination
```

The kernel source lives under contrib/sel4-*/src/kernel/sel4. In src/object/objecttype.c, the seL4_UntypedObject case constructs metadata. It does not initialize a full page for every new child. In src/object/untyped.c, resetUntypedCap can return immediately at a zero offset. Device memory must be accounted separately. Instrument each actual clearing call and record bytes from its size argument. Keep reset requests, zero-length resets, resumed resets and bytes cleared distinct.

Use per-CPU accumulators for calls, returned objects, elapsed ticks and bytes. Emit totals outside the frequent loop. Avoid serial output per object. Measure the cost of two consecutive timestamp reads. Report creation as a nested interval of the whole invocation. The residual includes work such as argument checks and capability management, depending on where the probes begin. Keep the reference kernel unchanged and verify the instrumented kernel by reading back the generated image.

On the host, vary preallocation on the same memfd backend. The historical prealloc switch uses a different memory backend. Changing both variables prevents attribution. On each run record the launch-to-init total, early retype duration, QEMU RSS, minor faults and KVM faults. Preallocation can move a cost earlier. Inspect the full timeline before recommending it. Never suppress guest clearing to obtain a faster result.

## 5. Kernel IPC and Genode RPC

An IPC microbenchmark measures the low-level exchange between kernel endpoints. The first workload is an empty call with a reply on the same CPU, crossing address spaces. Use the [seL4 benchmark project](https://github.com/seL4/sel4bench) as the reference for the measurement boundaries. Preserve the desktop kernel version, SMP settings, fastpath, accounting and mitigation configuration wherever possible. Report the configuration diff. If a benchmark is embedded in Genode, identify every wrapper that remains inside the timed region.

```text
client thread             server thread
    |   call(endpoint)         |
    +------------------------->|
    |   blocked                | receive
    |<-------------------------+ reply
    |   resumed                |
```

Time batches of calls after a warm-up. Compute round-trip ticks as the elapsed ticks divided by completed round trips. A reply can cost a different amount from a call. Dividing the round-trip result in half does not measure either independently. Record the cycle reader, placement and sample distribution. Compare with the [published benchmark table](https://sel4.systems/performance.html) only after matching what its columns measure.

For the Genode experiment, begin with repos/base/src/test/entrypoint/main.cc and the declarations in repos/base/include/base/rpc_client.h and rpc_server.h. Put the client and server in different protection domains. Create both and open their session before measuring steady-state calls. A same-process object invocation can avoid the IPC boundary.

- **RPC control.** Send a scalar, verify the returned value and time the completed round trip.
- **Delegation.** Transfer a preallocated dataspace capability. Measure repeated identities and fresh ones separately. Check that quota returns after releasing temporary references.
- **Memory.** Use Region_map::attach with a Dataspace_capability and attributes, inspect its result, read one byte on each selected page, repeat the reads and detach the mapping. Keep data initialization outside the timed path.
- **Interpretation.** Subtract only like-for-like operations. A dataspace attachment can trigger another service request. It is a separate operation from passing a capability.

## 6. Executable delivery

A ROM session supplies an immutable data object. For the disk depot, the cached file server must materialize a file before the loader can use it. Follow repos/os/src/server/cached_fs_rom/main.cc. The _submit_next_packet method requests file data. Main::handle_packets collects acknowledgements. The transfer’s process_packet checks the position, copies returned bytes into its destination, advances the seek position and seals the completed object. The caller releases the packet.

```text
ROM request -> allocate packet -> submit
                      ^              |
                      |      wait for completion
                      |              v
                      +--- more? <- copy bytes
                            |
                         seal ROM -> map -> first execution
```

Instrument before allocation as well as inside the existing GENODE-014 fill interval. Accumulate submit-to-ack time separately from time spent executing the copy. Waiting includes scheduling and service execution. Identify the executable by path, hash and byte count. The earlier 97 replies and roughly two seconds refer to an experimental seL4 build. A new disk snapshot does not flush Linux's page cache. A second request may reuse a sealed object. Demonstrate each case through the server branch actually taken.

## 7. V8 initialization and execution

The services use a standalone V8 build and retain a context between messages. Chromium also contains V8. Results from one engine do not establish the optimization tier of the other. The service source is repos/gems/experiments/js_services/src/app/js_service/main.cc. The host builds a V8 string, compiles the supplied program, runs it to obtain a function and stores the function for later messages.

```text
initialize platform and V8 once per process
for each startup sample:
    create fresh isolate with a recorded snapshot policy
    enter isolate and handle scopes
    create a fresh context and enter it
    compile identical JavaScript source
    run it and verify the returned function
    invoke function on known input, check result
    measure a warm batch separately
    clear persistent handles, leave scopes, dispose
```

A snapshot serializes initialized engine state. A custom context snapshot and the engine's built-in startup data are different mechanisms. Check the linked archive and initialization calls. Compare equivalent observable state across modes. Include the cost of producing and reading custom data separately from its restoration. A cached handle is not a restored context. If the port cannot support a chosen snapshot mode, record the diagnostic and the narrower comparison that did run. Retain JITless execution for this service experiment. The prior platform audit found that executable cache maintenance alone did not establish access-right changes.

## 8. Presentation

Read Window::present in repos/gems/experiments/web_browser/src/app/web_browser/main.cc. Width and height describe the incoming content. Stride is the distance in bytes between successive source rows. Top accounts for the toolbar or another vertical offset. Existing checks enforce bounds on the source stride, destination extent and framebuffer mapping. Preserve those checks.

```text
row_bytes = width * sizeof(Pixel)
for i in content rows:
    src = source + i * stride
    dst = framebuffer + (top + i) * row_bytes
    if mapping changed or bytes differ:
        copy row_bytes and extend changed interval
if any row changed:
    refresh from top + first through top + past - 1
```

GENODE-014/scripts/damage.h implements the row comparison. Its first and past values are relative to the content. Disjoint changes can force a refresh that covers unchanged middle rows. Count copied bytes separately from the area submitted to the compositor. The host test saved writes on sparse changes but paid for reads. An in-guest test must exercise the real GUI session and framebuffer mapping. Replay unchanged frames, a single-row change, scrolling and a full update. Include invalidation after remapping. Verify pixel identity against the original routine, report refresh latency and compare input-to-visible-frame delay when the capture resolution permits.

## 9. Record and review the result

Keep source edits or reproducible patches, the exact command, image hash, kernel configuration, database query, small derived table and the observed failure cases together. Record which engine came from the prepared source build. Keep disk images, credentials and high-volume raw captures out of Git. The ticket’s first design document defines the ordered acceptance criteria. Mark a measurement complete only when the recorded intervention and control support the claimed conclusion. A negative result can close a hypothesis. Missing instrumentation leaves it open.

For the first review, explain which component issued the operation, which clock measured it, what could overlap and what control would disprove the explanation. The reviewer should be able to reproduce your arithmetic from the compact evidence even when the original machine is unavailable.
