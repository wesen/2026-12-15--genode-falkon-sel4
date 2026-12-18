---
Title: Isolating desktop costs from memory initialization to framebuffer updates
Ticket: GENODE-015
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-010--integrated-browsing-and-service-recovery/scripts/03-boot.sh
      Note: Desktop launcher
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/scripts/06-pack-hw.sh
      Note: Package the development image
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/sources/primary-hw.txt
      Note: Manifest and smoke test
ExternalSources: []
Summary: Investigate desktop performance in six ordered experiments.
LastUpdated: 2026-12-18T14:46:18.136366307-05:00
WhatFor: ""
WhenToUse: ""
---

# Isolating desktop costs from memory initialization to framebuffer updates

The default desktop is now base-hw. Keep seL4 available for paired kernel measurements. Identify which work accounts for boot time and first frames, then measure steady-state costs separately. This ticket is open. No benchmark in the six-part investigation has been marked complete.

1. Read the [intern guide](design-doc/02-an-intern-guide-to-profiling-sculpt-from-physical-pages-to-visible-frames.md) and the [measurement plan](design-doc/01-measurement-plan-for-base-hw-and-sel4-desktop-performance.md).
2. Follow the [ordered tasks](tasks.md). Each task needs a reproducible control, evidence and a conclusion.
3. Read the [diary](reference/01-investigation-diary.md) for the platform change, including the desktop test.
4. Use [GENODE-014](../GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/index.md) for the existing probes and historical results.

## First experiment

Reconcile the resources available to init on each kernel. Reproduce the 8 GiB seL4 retype span, then rerun with only memfd page population changed. Record host faults and guest counters. Keep the seL4 kernel timestamp implementation fixed across each pair.

See [changelog.md](changelog.md) for decisions.
