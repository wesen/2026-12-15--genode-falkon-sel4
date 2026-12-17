---
Title: Two HTML applications on Sculpt without Qt
Ticket: GENODE-004
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/gems/experiments/native_html/build
      Note: Standalone client build
    - Path: repo://genode/tool/build-sculpt-source
      Note: Sculpt native profile
    - Path: repo://ttmp/2026/12/17/GENODE-004--two-html-applications-on-sculpt-without-qt/scripts/14-replay.sh
      Note: Complete replay
ExternalSources: []
Summary: Two Genode counters with standalone V8, native presentation, independent builds and verified input traces.
LastUpdated: 2026-12-17T12:39:32.50222459-05:00
WhatFor: Follow the implementation and reproduce or replay the measurements.
WhenToUse: Evaluating the Qt-free native profile on x86-64 Sculpt.
---

# Two HTML applications on Sculpt without Qt

## Results

The two local forms run without Qt on seL4 and base-hw. They share the original page script. V8 12.2.281.28 is built from the Chromium source distribution. Gumbo, litehtml and a native Genode painter replace the Chromium rendering stack. The native profile retains libc. The separate Blink result is a GN and Ninja dry run.

The two ordinary disks passed readback, guest input and exit checks. The independently built application's startup data differed. A third seL4 disk booted that client and reproduced all eight seL4 frames. Run `bash scripts/14-replay.sh` here to check the committed observations.

- [Laboratory instructions and evidence index](README.md)
- [Intern guide](design-doc/01-building-a-qt-free-html-runtime-on-genode-and-sel4.md)
- [Implementation chapter](reference/02-from-the-first-allocator-fault-to-a-standalone-genode-v8-build.md)
- [Application report](design-doc/02-running-html-applications-on-sel4-with-v8-and-litehtml.md)
- [Standalone V8 report](design-doc/03-building-standalone-v8-for-genode-without-compiling-qt.md)
- [Investigation diary](reference/01-qt-free-runtime-investigation-diary.md)
- [Tasks](tasks.md) and [changelog](changelog.md)

![Alpha and Beta after one submission each](sources/screenshots/sel4-final-04-ret.png)
