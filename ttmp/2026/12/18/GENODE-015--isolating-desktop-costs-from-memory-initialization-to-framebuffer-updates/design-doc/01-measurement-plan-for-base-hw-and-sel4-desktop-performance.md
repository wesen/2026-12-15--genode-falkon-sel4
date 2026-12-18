---
Title: Measurement plan for base-hw and seL4 desktop performance
Ticket: GENODE-015
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-010--integrated-browsing-and-service-recovery/scripts/10-serial/profile.py
      Note: Capture guest events and host counters
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/scripts/damage.h
      Note: Row change detection
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/scripts/phases.py
      Note: Compare phase timing
    - Path: repo://ttmp/2026/12/18/GENODE-015--isolating-desktop-costs-from-memory-initialization-to-framebuffer-updates/sources/primary-hw.csv
      Note: Initial base-hw control series
ExternalSources: []
Summary: Matched controls and evidence requirements from boot to presentation.
LastUpdated: 2026-12-18T14:46:18.824948186-05:00
WhatFor: ""
WhenToUse: ""
---

# Measurement plan for base-hw and seL4 desktop performance

## Scope and controls

Use the prepared x86-64 PC checkout on the i7-1165G7. Preserve Q35, KVM, CPU host, two vCPUs, 8192 MiB, memfd, e1000, the 1920×1080 VGA request, disposable writes and the same serial sink. These settings reproduce the deployed launcher. Use the same desktop application manifest on both kernels. The supported inputs are the local disk images below, their matching builds, and captures produced by GENODE-010. A bare seL4 benchmark has its own boot payload. Record any hardware or boot changes the benchmark requires.

| Role | Image | Question |
|---|---|---|
| Development | desk-hw.img | What does the current user see? |
| seL4 reference | desk-budget.img | Where does the unmodified utilization clock spend time? |
| Clock control | desk-clock-budget.qcow2 | What changes with the timestamp sequence alone? |
| Interactive seL4 experiment | desk-grow14.qcow2 | Does the desktop work with the experimental clock and higher cap ceiling? |

Inspect the backing chain and kernel hash before treating an overlay as a control. The clock experiment requires an equivalent unmodified overlay. A single launch number cannot explain which kernel work changed. [GENODE-014 measurements](../../GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/reference/02-benchmark-comparison.md) distinguish boot, GUI, two content frames and HTTP completion. The [new base-hw runs](../../GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/sources/primary-hw.txt) reached both frames in 11.102, 11.150 and 10.380 seconds. All three started the browser after Folio. The [earlier source-pair menu measurements](../../GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/reference/03-official-boot-controls.md) used the Falkon profile. They establish the resource discrepancy, not this desktop’s interaction latency.

### Shared measurement procedure

Run one guest at a time in tmux. Work in ~/code/others/sculpt-lab/source. Paths beginning with repos/ are relative to this checkout. Put new experiment scripts in this ticket’s scripts/ directory, small evidence in sources/ and bulky captures in ignored sources/local/. Use the existing GENODE-010 recorder and GENODE-014 analysis. Keep raw counters alongside derived values. Start with the following control pair and repeat in reverse order to expose drift.

```bash
tickets=~/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12
rec=$(realpath "$tickets"/17/GENODE-010--*/scripts/10-serial)
old=$(realpath "$tickets"/18/GENODE-014--*/scripts)
cmp ../desk-hw.img.sha256 ../desk-budget.img.sha256
python3 -B "$rec/profile.py" hw15a --image ../desk-hw.img --memfd
python3 -B "$rec/profile.py" sel15a --image ../desk-budget.img --memfd
python3 -B "$old/phases.py" hw15a sel15a
```

The recorder stores host monotonic receipt times. Subtract timestamps within one clock domain. Guest counters need frequency and ordering information. Pair begin and end events by run, component and operation identifier. Report overlapping spans as a union for elapsed time. Keep an interrupted operation visible as incomplete. Group host runnable delay, pressure, backing faults and backup CPU with each interval. An unavailable backup counter is unknown. Preserve failed attempts, sample distributions and the order of treatments. Repeat when the direction changes between paired runs or the effect is comparable to timing resolution. Record unresolved differences explicitly.

## 1. Memory initialization

Start at repos/base-sel4/src/core/include/initial_untyped_pool.h where Genode calls seL4_Untyped_Retype. The early loop subdivides larger ranges into smaller untyped objects. A 4 KiB object does not imply a newly resident physical page or a cleared page. Track ordinary RAM and device ranges separately. Reconcile the 8086 versus 5872 MiB handed to init in the earlier source controls using boot information, kernel reservations, excluded physical ranges and core allocations. The difference is a quota observation.

Instrument the built seL4 untyped invocation, object initialization, reset and clearing paths. Record actual call counts, object types, bytes touched and cycles in aggregate per CPU. Use separate counters for nested work and measure the cost of the probes themselves. Verify that clearing actually occurs in this interval. Preserve initialization and memory isolation throughout.

The existing prealloc launcher uses a different backend. Extend the memory-backend-memfd option in GENODE-010/03-boot.sh to toggle preallocation on the same backend. Count Linux minor faults, KVM mapping faults and resident memory changes with profile.py. Compare launch through init as well as the individual retype span. Preallocation can move work before kernel entry. Host fault counts alone cannot distinguish host page allocation from guest object creation.

**Completion evidence** includes a resource ledger, paired timing records for both memory policies, direct guest counters for clearing and object construction, and an explicit residual for overlapping or unattributed work. Preserve the seL4 accounting configuration throughout. Use base-hw as a whole-boot reference without assuming it implements seL4 retype.

## 2. seL4 IPC

Build the [sel4bench IPC workload](https://github.com/seL4/sel4bench) against our pinned kernel source and toolchain. Retain the generated kernel configuration and diff it against the desktop kernel. Package the benchmark root task using the same PC boot path. Pass the desktop launcher’s hardware arguments. Capture benchmark output directly since it has no Chromium frame markers. The official [benchmark guide](https://docs.sel4.systems/projects/sel4bench/) describes the workloads.

Start with the hot same-core call and reply between address spaces. Record affinity, message length, cache state, fastpath, mitigations, timer overhead and clock frequency. Then repeat with the experimental utilization clock. Compare like operations with [published seL4 results](https://sel4.systems/performance.html). Do not estimate IPC latency by dividing total boot time by VM exits.

**Completion evidence** includes a reproducible build, configuration differences, serial samples and per-operation cycles with timing overhead. Clearly label any configuration that could not be matched.

## 3. Genode RPC, mappings and capabilities

Use repos/base/src/test/entrypoint/main.cc for the RPC declarations and client pattern. Put client and server in separate components with distinct protection domains. A local entrypoint test alone misses the boundary. Compare an empty RPC with the same RPC carrying an existing dataspace capability. Hold allocation outside the loop. Separate repeated delegation of the same object from fresh identities. Check capability counts after releasing references.

Measure Region_map::attach, a read on first touch, subsequent reads and detach individually using repos/base/include/region_map/region_map.h. Reuse repos/base/src/test/rm_stress for mapping patterns where applicable. Vary sizes according to the allocation and transfer sizes recorded in the desktop traces. Verify data with a known payload and run identical clients on both backends.

**Completion evidence** includes operation-level timings, message sizes, capability counts, page faults and a result distinguishing delegation from allocation and mapping.

## 4. Chromium executable delivery

GENODE-014 recorded 97 packet replies and 1.892–2.064 seconds for a browser fill on the experimental seL4 clock. Re-establish that observation separately on base-hw using the same executable hash. Reuse scripts/instrument.py, rom.inc and phases.py in that ticket. Adapt the seL4-specific core selection before targeting base-hw. Begin before packet allocation, retain the existing fill interval, and mark the last seal, first mapping and browser entry.

Correlate file offsets with request, response, copy and blocking intervals in repos/os/src/server/cached_fs_rom. Compare the initial request with a second request in the same guest and verify whether it hits the cache. Record QEMU block bytes and host read bytes separately. A new disk overlay does not force cold host storage.

**Completion evidence** includes a timeline of the executable, packet counts and bytes, overlapping work, and an intervention on the measured dominant interval with a matched control.

## 5. V8 startup and execution

Start in repos/gems/experiments/js_services/src/app/js_service/main.cc. Time platform initialization, Isolate::New, the first Context::New, Script::Compile, Run and later invocations separately. A cached context skips creation. Use a fresh isolate for startup observations. Check the archive’s actual snapshot mode, then compare equivalent startup data with a controlled snapshot variation using the same V8 revision, flags and service program. Include snapshot generation, serialized bytes and restore cost separately. If a comparable build is unavailable, retain that gap.

Measure a deterministic local JavaScript operation with a checked result before adding service RPC. Report warm throughput apart from first use. Keep the standalone service JITless and identify the Chromium engine separately. No inference about browser tiers follows from service throughput.

**Completion evidence** includes a build manifest, timing for each boundary, verified output and a startup versus steady-state comparison.

## 6. Guest presentation

Use the copy loop and framebuffer refresh in repos/gems/experiments/web_browser/src/app/web_browser/main.cc. Start with GENODE-014/scripts/damage.h and present.cc and inspect repos/os/src/test/fb_bench. The sparse host experiment changed writes from 229,048,320 to 245,760 bytes across 60 frames. Its comparison still read memory. The guest test must account for the cost of reads and compositor work.

Compare full updates against selective row copies with corresponding refresh rectangles in the same guest. Preserve source stride, the toolbar offset and full invalidation after resize or remap. Test unchanged content, isolated rows including the last row, scrolling and a full repaint. Replay identical input on a local deterministic page. Check framebuffer pixels against the full-copy output at each settled frame and capture the visible result with QMP. Count bytes read and written, refresh calls, CPU time and input-to-frame latency.

**Completion evidence** includes pixel comparisons, refresh traces and timings for both sparse and full changes. Keep full updates if correctness or end-to-end benefit is unresolved.

## Later

- A native hardware comparison needs the same image and external timing endpoints.
- A current NOVA control would add another kernel port before the first two are attributed.
- Enabling standalone JIT needs separate permission-transition validation.
