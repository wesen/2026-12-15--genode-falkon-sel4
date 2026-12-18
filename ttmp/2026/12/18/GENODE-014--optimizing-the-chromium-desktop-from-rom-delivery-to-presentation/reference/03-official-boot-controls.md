---
Title: Official Sculpt boot controls and kernel isolation
Ticket: GENODE-014
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/scripts/menu.py
      Note: Framebuffer and bootstrap timing
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/sources/bootstrap14.jsonl
      Note: Entry series
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/sources/official14.jsonl
      Note: Launch series
ExternalSources: []
Summary: Compiler, boot and framebuffer experiments with the Chromium desktop.
LastUpdated: 2026-12-18T14:27:00-05:00
WhatFor: Local lab experiments
WhenToUse: Reproducing GENODE-014
---

# Official Sculpt boot controls and kernel isolation

On this Intel Core i7-1165G7, QEMU 8.2.2 with KVM can display the Sculpt menu about 5.6 seconds after process launch. With identical host and launcher settings the source-built seL4 configuration takes about 11.2 seconds longer than the source-built base-hw configuration. This difference includes Genode’s kernel-specific integration. No run establishes native performance or times a completed browser launch.

## Match the endpoint first

The [Genode 21.05 report](https://genode.org/documentation/release-notes/21.05) gives 2.3 seconds from entering the kernel to the Sculpt GUI. The [author’s account](https://genodians.org/nfeske/2021-04-07-performance) describes a Lenovo X250 as his test machine. We have neither his exact build nor an identical hardware endpoint. The [21.10 archive](https://genode.org/download/sculpt-archive) is a nearby release. The [26.10 release](https://genode.org/download/sculpt) is the control for our own images. Both disk hashes were checked against Genode.

Three interleaved trials per condition expose variability missed by a single observation. The sample is descriptive. Each boot uses disposable writes, Q35, host CPU passthrough, e1000 and off-screen graphics. The lab recipe uses memfd and requests 1920×1080. Both official images settled at 1024×768. The local pair displayed at 1920×1080. The upstream recipe uses the published KVM variant, one CPU, default VGA and default memory backing. QMP screenshots sample the Files and Components buttons at about 0.2 s intervals as in the previous experiment. The table reports median completion of the first matching sample.

| QEMU launch to menu | CPUs | MiB | Median | Range |
|---|---:|---:|---:|---:|
| Official 26.10, upstream recipe | 1 | 1024 | 5.61 s | 5.39–6.82 |
| Official 26.10, lab | 1 | 8192 | 5.52 s | 5.09–5.75 |
| Official 26.10, lab | 2 | 8192 | 5.63 s | 5.14–7.21 |
| Source Falkon, base-hw | 2 | 8192 | 5.63 s | 5.29–5.75 |
| Source Falkon, seL4 | 2 | 8192 | 16.81 s | 16.41–17.72 |

The difference between one and two virtual CPUs for stock Sculpt is smaller than the sampling interval. This does not predict SMP scaling for seL4. Both local images came from the source-built Falkon profile at Genode sculpt-26.10-2-gc0cc72e. No JavaScript workload was required for the endpoint. The medians of the serial time to initial resource assignment were 2.16 s on base-hw and 9.02 s on seL4. The [init excerpts](../sources/official14-init.txt) show a 2,214 MiB difference in available quota. It does not measure live heap. Aggregate runnable wait in QEMU threads still alive at capture remained below 0.16 s in the launch series. Restic-specific counters were unavailable. We cannot exclude host clock, scheduling or storage variation.

## Measure from the bootstrap

Serial output was absent on the official current release. A separate series paused QEMU before startup, attached GDB over a private Unix socket and used a hardware breakpoint at the first instruction of the loaded ELF. We extracted the third GPT partition with dd, inspected its GRUB config and read the entry address from the ELF header with debugfs and Python struct or readelf. On NOVA this is /boot/hypervisor at 0x202cb6. On base-hw this is the decompressed /boot/image-hw.elf.gz at 0x200078, including Genode bootstrap work. Neither disk was modified. GDB checked the program counter and detached. The host monotonic timestamps around detach bracket resume. The previous negative sample start minus detach completion and the first positive completion minus detach start form an observation interval. This assumes the buttons remain visible once drawn.

| Official release, 2 CPUs, 8 GiB | Median observed interval | First positive upper bounds |
|---|---:|---|
| 21.10 NOVA | 3.13–3.35 s | 3.337, 3.353, 3.347 s |
| 26.10 base-hw | 4.30–4.51 s | 4.409, 4.817, 4.508 s |

![Archived Sculpt](../sources/screenshots/bootstrap141-nova.png)

![Current Sculpt](../sources/screenshots/bootstrap141-hw.png)

The historical release approaches the published time. The residual includes the version, boot policy, hardware, virtualization and endpoint differences. The actual virtualization penalty requires the same image and start/end markers on native hardware. The debugger trials and normal launches are independent samples.

## What changes with the kernel

Both configurations keep isolated address spaces and capability-mediated RPC. In base-hw, repos/base-hw/src/core/kernel/pd.h stores a capability allocator and object reference tree per protection domain. The lookup in thread.cc uses the sender’s own tree. An integer copied into an ordinary message does not transfer authority. A service must explicitly delegate the capability. Genode documents [kernel capability protection](https://genode.org/documentation/release-notes/15.05) and [core’s shared privilege with base-hw](https://genode.org/documentation/genode-foundations/24.05/under_the_hood/Execution_on_bare_hardware_%28base-hw%29.html).

With [seL4](https://www.genode.org/documentation/articles/sel4_part_3), core runs in user mode with considerable authority over system resources. Genode builds on seL4 kernel objects, capability spaces and untyped memory. The initial subdivision work appears in repos/base-sel4/src/core/include/initial_untyped_pool.h. The extra work measured here is specific to this port and configuration. [Proof coverage varies by configuration](https://docs.sel4.systems/Hardware/) and [multicore configurations lack verification](https://docs.sel4.systems/projects/microkit/roadmap.html). Our modified SMP guest and the whole desktop carry no such proof.

For interactive browser development, use base-hw as a performance baseline. Keep seL4 for independent kernel enforcement and experiments on capability allocation, mapping and accounting. Components that share one Chromium address space still share its authority on either kernel.

## Reproduce

From the prepared lab source directory with the ticket scripts path assigned as in [the reproduction guide](../scripts/01-reproduction.md), run the following in tmux with fresh capture names. The first series expects the official 26.10 image and both local source images one level up. The second fetches the historical release if absent. To check just the committed evidence use the last command.

```bash
bash "$s/02-stock.sh" repeatLaunch
bash "$s/04-entry.sh" repeatEntry
python3 -B "$s/05-check.py" official14 bootstrap14
```
