---
Title: Tracing launch latency from file reads to visible frames
Ticket: GENODE-017
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/base/src/lib/ldso/main.cc
      Note: Dynamic linker entry points
    - Path: repo://genode/repos/gems/experiments/web_browser/gn/browser.cc
      Note: Content frame delivery
    - Path: repo://genode/repos/os/src/server/cached_fs_rom/main.cc
      Note: Transfer packet and seal boundaries
    - Path: repo://ttmp/2026/12/18/GENODE-017--desktop-startup-and-interactive-performance/scripts/01-costs.py
      Note: Recalculate within-clock measurements
ExternalSources: []
Summary: Locate and reduce launch, memory and presentation costs with controlled guest measurements.
LastUpdated: 2026-12-18T16:12:05.65049055-05:00
WhatFor: ""
WhenToUse: ""
---

# Tracing launch latency from file reads to visible frames

A browser launch begins before Chromium executes its first instruction. Sculpt has to obtain an executable, make its memory accessible, start a component and deliver a visible frame. When the first window takes several seconds to appear, a single timestamp in the browser misses much of the work. This ticket follows one launch through the components responsible for each interval.

The target is the Qt-free x86-64 desktop on base-hw under QEMU/KVM. Start with the existing two-vCPU, 8 GiB, demand-backed memfd configuration. Use the pinned desktop from GENODE-016 for final comparisons. Instrumentation development can begin on the prepared image, with a separate build identifier. Use seL4 for paired kernel controls. Keep external websites out of timed fixtures because their content and network paths change.

## What the earlier measurements establish

The GENODE-015 transfer probe observed a 203,114,448-byte browser. The normal transfer required 97 packets. Halving packet capacity required 194. The following [derived measurements](../sources/probe.csv) are calculated by [01-costs.py](../scripts/01-costs.py) from the recorded guest ticks and sampled host counters.

| Trial | Mean submit-to-ack interval | Total copy time | QMP device bytes per browser byte |
|---|---:|---:|---:|
| Normal 1 | 16.36 ms | 79.13 ms | 1.027 |
| Half 1 | 31.64 ms | 102.71 ms | 1.890 |
| Half 2 | 31.24 ms | 86.87 ms | 1.890 |
| Normal 2 | 35.70 ms | 109.60 ms | 1.201 |

Run `python3 -B scripts/01-costs.py` from this ticket. The calculation divides aggregate acknowledgement ticks by the guest TSC frequency and completed packet count. It divides the sampled block-byte delta by the guest's confirmed payload length. The first result is a mean elapsed wait and the second is a ratio across different observation boundaries.

A constant per-packet delay does not explain this series. The normal measurements alone span both half-size measurements. The device samples include other clients, and host runnable delay varied during the original runs. The ratio of 1.890 motivates examining read amplification. It cannot establish which client submitted the extra reads.

Reservation happened before this bracket. The fill measurements assigned 95.16–98.56% of their elapsed guest time to submission through acknowledgement. That interval includes waiting to run and other components' work. The earlier guest probe did not exercise a second browser launch. A warm service ROM observation cannot answer that question.

## x4n0 — follow the file request

A ROM session gives a client read-only access to a dataspace. A dataspace describes memory that another component can attach to its address space. The cache server must fill that memory before it can publish a sealed executable. Publishing the bytes, attaching them and faulting in the code are distinct events.

```text
desktop requests launch
    cached_fs_rom reserves RAM
        file-system packet submitted ───────────────┐
          server receives and resolves offset       │ wait measured today
            block requests, completion and decode   │
          server returns acknowledgement            │
        cache handler runs ◀────────────────────────┘
        copy and coherence → next packet or seal
    child ROM available → ELF mapping → component entry
    Chromium content callback → GUI refresh → observed page change
```

Start in Genode's `repos/os/src/server/cached_fs_rom/main.cc`. Follow `_alloc_packet()`, `_submit_next_packet()`, the acknowledgement handler's `packet.position()`, `memcpy`, `cache_coherent` and `_cached_rom.seal()`. The current transfer reuses a packet and advances `_seek` upon completion. The transfer counter in GENODE-015 currently exists only in the cache server. A comparable number in another component is not automatically the same request.

First record the route actually used by the packaged browser, from the generated Sculpt deployment and runtime session labels. Inspect the mounted file-system implementation before instrumenting it. A VFS adapter and a filesystem that talks directly to a block device have different queue boundaries. Identify the service that receives the file handle, the block provider and any caches in between. Preserve the resolved route with the run. Do not assume a component from its source directory name.

### An event that can be joined

Extend GENODE-010's existing `scripts/10-serial/{profile.py,schema.sql,serial_db.py}`, and the GENODE-013 console. Preserve raw console lines. Add a normalized packet table and a view that finds incomplete spans. The following row is a proposed format. It is not a current recorder command.

```text
run  producer   clock      transfer packet offset   wanted  actual stage       ticks
r1   rom_cache  guest_tsc  2        1      2095584  2095584 ...    submit      ...
r1   fs_server  guest_tsc  2        1      2095584  2095584 ...    fs_receive  ...
r1   fs_server  guest_tsc  2        1      2095584  2095584 ...    fs_reply    ...
r1   rom_cache  guest_tsc  2        1      2095584  2095584 ...    ack         ...
```

The packet index here starts at zero. Offset and length describe the request, while a completed read also records the actual bytes returned. The final packet may be short. Use a run identifier, component incarnation, session identity, transfer and per-transfer sequence. Reused packet slots and recurring offsets make pointer values unsuitable identifiers.

For the first control, isolate one file transfer and join matched requests by the verified session, file identity, offset, requested size and occurrence. Count ambiguous and unmatched rows. For concurrent or retried requests, add a trace identifier at the shared file-system packet interface in an instrumented build, update both endpoints and make the adapter carry it to the reply. Rebuild all participants together. Preserve a separate parent-to-child relation for block operations, including split reads, readahead and shared requests. Avoid assigning shared I/O exclusively to the browser.

```text
on packet submission:
    assign trace ID and record requested range and guest counter
on server receive, block submission, completion and reply:
    record event with the same parent and any child request identities
on cache acknowledgement:
    record actual range, copy interval and next seek
on transfer close:
    check coverage against the exact file length
    report missing events, duplicate ranges, overlap and unassigned device I/O
```

Use guest TSC intervals within one producer first. Check clock frequency, vCPU migration and skew with a guest round-trip calibration before subtracting timestamps across CPUs. Retain separate host monotonic sample boundaries. QMP block statistics cover the device during a sampled interval. Never subtract their cumulative time from a guest TSC duration. For overlapping reads, compute the union of intervals on the critical path rather than summing work done concurrently.

The lowest-cost control is the current aggregate counter build. Compare it with tracing off and with per-packet traces enabled. Buffer fixed records in the guest and drain after the measured path. Derive capacity from the number of packets and instrumented stages, count overflow and mark the affected samples incomplete. Per-event serial output during a timed launch would perturb the schedule we want to measure.

## cd9d — separate cache lifetime, loader work and RAM

Record first launch, close and relaunch without rebooting. Capture the cache server's identity and whether it retained a sealed entry between launches. Then repeat after restarting that server in a disposable configuration. A host page-cache hit can occur in all three runs. Avoid globally dropping caches on a shared machine.

Add application entry markers in `repos/gems/experiments/web_browser/src/app/web_browser/main.cc`. Inspect `repos/base/src/lib/ldso/main.cc`, `shared_object.cc` and the child creation path for segment attachment and relocation. Include the initial executable mapping performed before dynamic linking. First access is a separate observation from successful attachment. Attribute only measured segment and fault costs. Synthetic RPC timings from GENODE-015 are a control for mechanism, not a multiplier for the executable size.

For memory, compare an otherwise identical browser built with the earlier allocation path and the recovered sparse pool. Validate both variants with GENODE-006's allocator check and GENODE-012's region-map test. Track virtual reservation, backed dataspace bytes, quota delegated to the region-map service, caps, isolate heap usage and QEMU resident memory separately. A nominal 512 MiB address reservation does not measure any of the other quantities. Exercise first use, growth, release, reuse and component exit. Check guard behavior and zero contents after reuse in a disposable test component. Retain the old path as the experimental control only.

## 9h1w — follow the first frame and a subsequent input

Use the GENODE-015 canvas and captured keyboard interactions. Log the Chromium callback, GUI refresh return and the QMP bounds between last unchanged and first changed page observations. Measure startup and steady-state changes separately. The measured row-comparison experiment cut writes by 56% but increased reads and did not reliably lower visible latency. Keep full updates as the reference.

Evaluate damage supplied by the producer before adding another destination scan. Follow the frame sink into `web_browser/gn/browser.cc`, the callback API in `gn/browser_api.h` and the native presentation code. Establish which output coordinate space the damage describes. If that information is unavailable on a path, keep full copies there. Test clipped rectangles, scroll, buffer replacement, overlapping windows and a full colour change. Compare settled page hashes and record reads, writes, calls, QEMU CPU and visible latency bounds. GENODE-019 adds a separate shell scene identifier so a chrome update can be distinguished from an app repaint.

## Deciding whether to adopt a change

Pair baseline and candidate in both orders using the same executable fixture, kernel configuration, display size and host backing. Keep the observed host run queue, pressure, KVM exits, backup activity when available and guest image hash with every run. Do not silently remove slow runs. Report individual pairs and their spread. Repeat when the direction changes with order or observed host contention instead of declaring a gain from one favorable run.

The dashboard should let a reviewer select a single run, read a launch timeline, expand one transfer into its packet rows and see where evidence ends. Separate guest durations from sampled host tracks. Use the existing console and linked SQLite data instead of a second recorder. Label missing events and show the denominator next to ratios. A faster result is eligible for a default change only with equivalent pixels and input semantics, complete measurement coverage and a repeatable end-to-end benefit. A negative result with a bounded explanation also closes an investigation.

**Later**

- Test pipelining only if queue and service measurements show independent work that can overlap.
- Evaluate persistent shared executable mappings after proving the cache retention and first-touch costs.
- Keep seL4 timestamp ordering and memory reset policy in their own kernel review. The faster experimental clock has different serialization semantics.
