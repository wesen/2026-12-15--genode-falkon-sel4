---
Title: Booting Sculpt with Falkon on seL4
Ticket: GENODE-001
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/build-falkon.sh
      Note: Image build command and partition naming
    - Path: abs:///home/manuel/code/others/sculpt-lab/genode-26.10/repos/gems/sculpt/falkon-pc.sculpt
      Note: Browser deployment selection
    - Path: abs:///home/manuel/code/others/sculpt-lab/run-falkon.sh
      Note: QEMU configuration
ExternalSources: []
Summary: Build and test the Sculpt browser stack while isolating kernel-specific failures.
LastUpdated: 2026-12-16T09:02:17.000420313-05:00
WhatFor: ""
WhenToUse: ""
---

# Booting Sculpt with Falkon on seL4

## Question and scope

Can a Genode system boot on seL4, start a Chromium-based browser from local storage and render a page under KVM? A working system would give us a concrete way to inventory the operating-system services used by Chromium before attempting a POSIX-free port.

The experiment covers the Genode `sculpt-26.10` tree at `04b91c7` with local changes, the x86-64 PC target, QEMU 8.2.2 Q35 on Intel KVM, and the signed `cproc/pkg/falkon_qt6-jemalloc/2026-10-27` package. The comparison kernel is Genode base-hw. Both guests use the same browser deployment. No physical board or other CPU architecture has been tested.

## Boot and application path

```text
QEMU Q35  →  GRUB / Bender  →  seL4  →  Genode core and init
                                              ↓
                                  Sculpt runtime and discovery
                                 /             |              \
                           AHCI and ext2   GUI and boot_fb   pc_nic and router
                                 \             |              /
                                   Falkon → QtWebEngine
                                             ↓
                                     Chromium, Blink, V8
```

The boot image holds Genode's initial components. The ext2 partition also holds `/depot`. Sculpt discovers the GPT label `GENODE*` and uses that filesystem for the deployment. The browser uses Genode libc, VFS, lwIP and software graphics. Its packaged arguments include `--single-process` and `--no-sandbox`. Treat guest web content as untrusted and use a disposable profile. The research goal remains a runtime without POSIX dependencies.

## Decisions and evidence

| Decision | Simplest alternative | Reason |
| --- | --- | --- |
| Build the seL4 base from pinned source | Download the complete base | The release depot returned HTTP 404 for the requested seL4 base. The local build produced the kernel, core, loader and timer. |
| Reuse signed Falkon and Qt binaries | Build Chromium immediately | Existing packages let us test storage, display and IPC independently of a large browser compilation. The result is an image build with a locally compiled seL4 base. |
| Put the package tree on disk | Import the package tar into RAM at boot | The extracted depot measured 576 MiB. The seL4 boot script requests a 256 MiB relocation window. Separating the depot kept the initial ELF near 95 MiB. |
| Compare base-hw with seL4 | Debug only seL4 | With the same deployment base-hw logged extension initialization. That narrows the first investigation to earlier boot stages on seL4. |
| Use QEMU user networking and E1000 | Start offline | The user wants online tests. The existing PC driver includes E1000 and QEMU supplies it without a host bridge. |

Two vCPUs accommodate the GUI affinity at CPU index 1. The 6 GiB test allocation gave init 5728 MiB in the guest and covers Falkon's declared 2 GiB quota plus platform services. These are test settings, not minimum requirements.

> The following captures the initial experiment design. The [technical report](02-running-chromium-on-sel4-with-genode-sculpt-os-and-falkon.md) documents the resolution and completed tests.

## First unresolved boundary

At 1024×768, a reported pitch of 4096 bytes gives a 3 MiB framebuffer. `Boot_fb::Mode::ram_quota()` adds 1 MiB. The PC discovery component writes the resulting 4 MiB into the live board option. Increasing the static option from 8 to 16 MiB left the warning in place. The source explains why that edit can be lost. It does not establish the necessary quota.

On resumption, measure the live quota after discovery and record page-mapping allocations. Rebuild the affected discovery component for a controlled comparison that preserves the configured minimum. Verify its version in the image. Editing the source alone has no effect on a previously downloaded binary. Keep resolution and guest memory fixed for the comparison.

## Acceptance tests

1. Verify the final disk with `sgdisk --verify` and inspect partition 3 and the GRUB kernel selection.
2. Capture seL4 entering user space, then require a visible Sculpt desktop with responsive input. Record display dimensions and any resource warnings.
3. Confirm Falkon's window opens and a local HTML page updates the DOM after a click. A process log alone cannot prove rendering.
4. Confirm DHCP and DNS, then load an HTTPS page and a larger interactive page. Record URL, visible result and any certificate or profile errors separately for each kernel.

## Later

- Compile Falkon and QtWebEngine from source once the signed package baseline can render a page.
- Inventory POSIX calls at the libc and VFS boundaries after the baseline is repeatable.
- Validate physical hardware after separating VM-specific behavior from Genode behavior.

## References

The [Sculpt 26.10 manual](https://genode.org/documentation/articles/sculpt-26-10) describes the standard image workflow. The [seL4 Summit demonstration](https://sel4.systems/Summit/2025/slides/sculpt-os.pdf#page=17) establishes precedent for native Falkon on Sculpt and seL4. The local measurements are recorded in the [diary](../reference/01-investigation-diary.md).
