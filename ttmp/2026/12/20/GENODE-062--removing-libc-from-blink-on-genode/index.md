---
Title: Removing libc from Blink on Genode
Ticket: GENODE-062
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: A dependency-by-dependency plan for the packaged Blink window, with a verified ELF audit and a native component experiment.
LastUpdated: 2026-12-20T17:28:24.467448774-05:00
WhatFor: Choose the next independent slice of a libc-free Blink port.
WhenToUse: Before changing the renderer, service routes or runtime libraries.
---

# Removing libc from Blink on Genode

## Goal

Plan an incremental port of the packaged `blink_window` renderer. Each step identifies the dependency it can retire, the runtime still needed to boot, and the test that justifies moving on. The design preserves separate application workers. It does not claim a port of Chromium’s web browser.

## Where to start

- [Implementation guide for a new intern](design-doc/01-how-to-run-blink-on-genode-primitives-without-libc.md)
- [Guest results for NSS and direct ROM resource access](reference/02-guest-results-for-nss-and-direct-rom-resource-access.md)
- [Investigation diary](reference/01-investigation-diary.md)
- [Task status](tasks.md) and [change history](changelog.md)

## Delivery

The client also confirmed `GENODE 062 Guest results for NSS and ROM access.pdf` in `/ai/2026/12/20/GENODE-062` from the addendum at `4e5ec8b`.

The reMarkable client confirmed cloud delivery of `GENODE 062 Removing libc from Blink on Genode.pdf` to `/ai/2026/12/20/GENODE-062`. The uploaded guide is from commit `82d5ebd`. Step 4 of the diary records the receipt.

## Experiments

Run `/usr/bin/python3 scripts/03-replay.py` from this ticket in the lab checkout. Compare against [the reference output](sources/replay.txt). This reads the neighboring GENODE-061 startup measurements.

- [Image audit](scripts/01-dependencies.py) and [all symbol observations](sources/dependencies.txt). The image is required only to repeat the extraction.
- [Base-only test component](scripts/probe/src/app/native62/main.cc), [build script](scripts/02-probe.sh) and [tested ELF properties](sources/probe.txt).
- [Selected serial output](sources/native-serial.txt), [independent parent observation](sources/native.report), [trial inputs](sources/native-inputs.json) and [module hashes](sources/native-series.json).

The control exercised Genode ROM and Timer in the Tasks UI slot. It contained no renderer. The complete Blink port remains future work.

- [ROM payload and GRIT test](scripts/04-rom-data.py) and [the actual lengths and resource counts](sources/rom-data.txt).
- [Guide checks](scripts/05-check-guide.py) for relative links, code blocks and shell syntax.
- GENODE-061 contains the [test-only pack implementation](../GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/packs.patch) and [generated configuration and English string checks](../GENODE-061--investigate-a-10-mib-budget-per-blink-window/scripts/20-packs.py). The full renderer subsequently linked. Both isolated experiments passed the guest edit and zoom checks. The [guest results](reference/02-guest-results-for-nss-and-direct-rom-resource-access.md) record the measurements.
