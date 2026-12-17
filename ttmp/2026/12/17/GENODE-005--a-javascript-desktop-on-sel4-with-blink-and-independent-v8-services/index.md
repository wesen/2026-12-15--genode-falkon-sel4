---
Title: A JavaScript desktop on seL4 with Blink and independent V8 services
Ticket: GENODE-005
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Build a Qt-free Chromium desktop on seL4 alongside standalone V8 services."
LastUpdated: 2026-12-17T13:46:49.674009696-05:00
WhatFor: "Track the roadmap and its milestone tickets."
WhenToUse: "Start here for the project."
---

# A JavaScript desktop on seL4 with Blink and independent V8 services

Start with the [intern guide](design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md). It describes the existing system, the implementation sequence and how to distinguish rendering, service, persistence and browsing results. The [diary](reference/01-implementation-diary.md) records the experiments and decisions. See the [task list](tasks.md) and [changelog](changelog.md) for current progress.

## Roadmap

1. [GENODE-006](../GENODE-006--blink-in-a-native-genode-window/index.md) brings up a Qt-free Blink frame and a shared document context.
2. [GENODE-007](../GENODE-007--standalone-v8-services-and-persistent-state/index.md) builds separate V8 components with routed state and persistent storage.
3. [GENODE-008](../GENODE-008--the-javascript-desktop-on-sculpt/index.md) turns the services into a clean, functional desktop.
4. [GENODE-009](../GENODE-009--a-qt-free-chromium-browser-for-genode/index.md) implements the independent networked Chromium browser.
5. [GENODE-010](../GENODE-010--integrated-browsing-and-service-recovery/index.md) checks the integrated experience and reports public site and controlled sign-in results independently.
6. [GENODE-011](../GENODE-011--a-chromium-renderer-in-a-separate-genode-process/index.md) brings the measured separate Chromium renderer into a visible Sculpt session.
7. [GENODE-012](../GENODE-012--sparse-backing-for-chromium-memory-pools-on-genode/index.md) measures the physical cost of the Chromium pools and tests sparse backing.

The previous standalone V8 demonstration is GENODE-004. Its Gumbo and litehtml renderer is useful for comparisons. The new target requires actual Chromium rendering.

## One integrated acceptance run

Use one named seL4 disk image on the QEMU/KVM PC configuration. Record the image and application SHA-256 digests, the source commits, and the startup and display settings. The desktop pair uses a 1920 × 1080 display. The small single-window experiments remain useful controls. Combining successful stages from different executables does not qualify the final run.

1. **Build and launch.** Use the independent GN targets and the standalone V8 service archive. Audit the final link inputs and every ELF in the image, including dynamically loaded plugins. Verify a full boot and inspect the local document.
2. **Separate public content.** Run Chromium browser and renderer in distinct Genode protection domains. Verify the actual GUI, NIC and service routes. The public page cannot invoke Folio's native calls. Confirm ordinary pointer, scrolling, keyboard and history behavior across multiple navigations.
3. **Browse a public catalog.** Start at a public landing page, submit a search, inspect an item, and use the native Save command. Check the offer before confirming. Keep a separate Amazon compatibility table for landing, search, results, details, sign-in and authenticated account. Leave an unobserved stage open. No test may rely on private credentials in a captured guest.
4. **Use the independent applications.** Verify the saved public address and an edit through the console. With an unsaved change still visible, restart the browser. Check service lifetimes and acknowledge another save. Disconnect the virtual interface, edit locally, and restore normal traffic. Close QEMU and verify both the disk record and a new boot.
5. **Test the account boundary.** Check the controlled origin's disposable visitor, reload, network recovery, sign-out and a fresh temporary profile. Check rejection of the expired certificate. Report Amazon account results separately.
6. **Measure and publish.** Capture a common state report at each point of interest. Distinguish assigned quota, live Genode RAM dataspaces, assigned Chromium address ranges, Blink allocator totals and V8 heap statistics. Store the raw evidence needed for reproduction, the limits and a screenshot sequence with the tickets. Publish the milestone articles in go-go-parc and verify the remote revisions.

The [memory study](../GENODE-012--sparse-backing-for-chromium-memory-pools-on-genode/index.md) checks whether each identical 512 MiB address range can be retained with substantially less physical backing. Use working-set measurements to qualify its inclusion in the final demo. The simplest baseline remains the aligned libc mapping. A performance improvement cannot justify a change in layout correctness or loss of emergency memory guards.

## Later

- **Physical hardware.** Board-specific boot, firmware, graphics and network drivers require an identified machine and their own qualification run.
- **Complete POSIX removal.** The current Genode libc interfaces still support V8, Chromium and their dependencies. The [ELF inventory](../GENODE-012--sparse-backing-for-chromium-memory-pools-on-genode/sources/libc-imports.txt) gives concrete starting points.
- **Production credentials.** This prototype does not establish a production browser sandbox or a secure personal account workflow.
