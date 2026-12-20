---
Title: Removing libc from Blink on Genode
Ticket: GENODE-062
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "A dependency-by-dependency plan for the packaged Blink window, with a verified ELF audit and a native component experiment."
LastUpdated: 2026-12-20T15:44:14.632499791-05:00
WhatFor: "Choose the next independent slice of a libc-free Blink port."
WhenToUse: "Before changing the renderer, service routes or runtime libraries."
---

# Removing libc from Blink on Genode

## Goal

Plan an incremental port of the packaged `blink_window` renderer. Each step identifies the dependency it can retire, the runtime still needed to boot, and the test that justifies moving on. The design preserves separate application workers. It does not claim a port of Chromium’s web browser.

## Where to start

- [Implementation guide for a new intern](design-doc/01-how-to-run-blink-on-genode-primitives-without-libc.md)
- [Investigation diary](reference/01-investigation-diary.md)
- [Task status](tasks.md) and [change history](changelog.md)

## Experiments

Run `/usr/bin/python3 scripts/03-replay.py` from this ticket in the lab checkout. Compare against [the reference output](sources/replay.txt). This reads the neighboring GENODE-061 startup measurements.

- [Image audit](scripts/01-dependencies.py) and [all symbol observations](sources/dependencies.txt). The image is required only to repeat the extraction.
- [Base-only test component](scripts/probe/src/app/native62/main.cc), [build script](scripts/02-probe.sh) and [tested ELF properties](sources/probe.txt).
- [Selected serial output](sources/native-serial.txt), [independent parent observation](sources/native.report), [trial inputs](sources/native-inputs.json) and [module hashes](sources/native-series.json).

The control exercised Genode ROM and Timer in the Tasks UI slot. It contained no renderer. Implementation of the incremental Blink port remains future work.
