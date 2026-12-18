---
Title: Investigation diary
Ticket: GENODE-015
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Platform change, test evidence and investigation decisions."
LastUpdated: 2026-12-18T14:46:19.568698329-05:00
WhatFor: ""
WhenToUse: ""
---

# Investigation diary

## Step 1: Move daily development to base-hw and define the measurement order

The primary desktop now runs the same applications with the Genode kernel. All three recorded boots produced both first-frame markers. A separate interactive smoke test captured the Chromium browser beside Folio after navigating to example.org. The six requested investigations remain open.

### Prompt Context

**User prompt (verbatim)**

```text
make base-hw the primary desktop dev platform.

Then create a new ticket to investigate:

  In priority order:

  1. Memory initialization. Separate kernel object creation, memory clearing and physical host memory
     allocation.

  2. Kernel benchmarking. Run seL4 IPC microbenchmarks under our exact KVM configuration.

  3. Genode RPC benchmarking. Measure real cross-component calls, dataspace attachment and capability
     transfers.

  4. Executable delivery. Investigate the remaining two seconds spent loading Chromium.

  5. V8 startup and execution. Measure isolate creation, context creation, snapshots and JavaScript throughput
     independently.

  6. Graphics presentation. Test selective framebuffer updates inside the guest. The host-side experiment
     already reduced writes from 229 MB to 246 KB for a synthetic sparse-update workload.

---

before though, answer question: NOVA still active? why did sculpt move away from it?
```

**Assistant interpretation** — Answer the NOVA question first, change the actual launch and measurement defaults, then create an ordered investigation ticket.

**Inferred user intent** — Provide a quicker daily system while retaining the seL4 controls needed for meaningful comparative measurements.

**Commit (code)** — 5f2394d — Use the verified base-hw Chromium desktop by default and retain seL4 controls

### What I did

- Checked upstream NOVA activity and the Genode-specific alex-ab/NOVA r10 branch pinned by repos/base-nova/ports/nova.port. Consulted the [Sculpt release rationale](https://genode.org/news/sculpt-os-release-26.10). Built desktop hw with GENODE-014/scripts/06-pack-hw.sh, switched try-web and profile.py, and expanded check-launch.sh. Created this ticket through docmgr and added the six tasks in order.

### Why

- The earlier kernel comparison used Falkon. The development workload is the Qt-free browser with Folio and standalone V8 services. I rebuilt the boot image against an identical staged application manifest to avoid changing both workload and kernel.

### What worked

- All 41 files matched the seL4 reference manifest. The packer examined 37 ELF files. The three recorder runs reached both frames at 11.102, 11.150 and 10.380 seconds. Running bash scripts/smoke.sh primary14aweb from the source tree using the ticket script path produced a second content frame and HTTP 200. The dry launcher verified the two defaults, CPU override, reference, fast and trace selections. The serial ingestion suite passed three tests.

### What didn't work

- curl -fsSL 'https://api.github.com/repos/genodelabs/nova/commits?per_page=2' returned HTTP 404. The local port named alex-ab/NOVA instead. The official navigation screenshot still shows boxes in several non-Latin lines. Page success did not fix font coverage.

### What I learned

- The first frame of Folio arrived before the browser in all three runs. GENODE-014/scripts/phases.py recorded zero mapping failures and zero ROM flush markers for the three base-hw boots. These observations alone cannot attribute the boot improvement.

### What was tricky to build

- The root filesystem had about 1.3 GiB free before packaging. I probed a temporary private directory in /dev/shm, then copied the existing build, packer and checker there so readback could run without a second persistent image. I shared the original depot and boot template. The manager patch was reversed and git diff verified restoration. The quota include skips the seL4 archive replacement for base-hw.

### What warrants a second pair of eyes

- Verify the image path and backend for historical comparisons. The recorder defaults changed, so seL4 trials should always pass --image. The GTK arguments were checked with a dry launch. Interactive actions were sent to a headless guest using the monitor.

### What should be done in the future

- Work through tasks.md in order. The first question is how much physical memory is cleared or newly backed inside the initial seL4 object creation interval. Both kernels provide capabilities. Neither the memory quota nor the boot result demonstrates how much host RAM a process used.

### Code review instructions

- Read GENODE-014/scripts/01-reproduction.md and sources/primary-hw.txt. Compare the two manifests. Run bash GENODE-013/scripts/check-launch.sh with the full ticket path. Inspect the screenshots in GENODE-014/sources/screenshots/primary14aweb-*.png. See this ticket’s design document before collecting a new run.

### Technical details

- QEMU used KVM, Q35, host CPU, memfd, 8192 MiB, two vCPUs and disposable disk writes. Source-built Chromium and standalone V8 came from the prepared local depot. I repackaged the already compiled application binaries. I did not rebuild either engine. Raw boot databases remain with the GENODE-010 recorder. The derived series is in sources/primary-hw.csv.
