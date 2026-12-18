---
Title: Isolating desktop costs from memory initialization to framebuffer updates
Ticket: GENODE-015
Status: complete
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
LastUpdated: 2026-12-18T15:29:43.684008578-05:00
WhatFor: ""
WhenToUse: ""
---

# Isolating desktop costs from memory initialization to framebuffer updates

The default desktop is now base-hw. Keep seL4 available for paired kernel measurements. Identify which work accounts for boot time and first frames, then measure steady-state costs separately. All six experiments are complete. Read the [results and reproduction instructions](reference/02-experimental-results-and-reproducibility.md) for measurements and limitations.

1. Read the [intern guide](design-doc/02-an-intern-guide-to-profiling-sculpt-from-physical-pages-to-visible-frames.md) and the [measurement plan](design-doc/01-measurement-plan-for-base-hw-and-sel4-desktop-performance.md).
2. Follow the [ordered tasks](tasks.md). Each task needs a reproducible control, evidence and a conclusion.
3. Read the [diary](reference/01-investigation-diary.md) for the platform change, including the desktop test.
4. Use [GENODE-014](../GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/index.md) for the existing probes and historical results.

## Source recovery

See the [patch inventory and recovery guide](reference/03-source-changes-and-patch-recovery-guide.md) for the final gitlink, dependency variants and independent replay. The original audit describes the checkout before recovery.

## Decisions

Keep the two-vCPU base-hw desktop with demand-backed memory. Retain the reference seL4 image and experimental clock separately. Keep the normal ROM packet size, built-in V8 initialization and full-frame updates. The strongest remaining browser question is how file-system requests spend the time between submission and acknowledgement.

See [changelog.md](changelog.md) for the implementation sequence.
