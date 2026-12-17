---
Title: Sparse backing for Chromium memory pools on Genode
Ticket: GENODE-012
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Account for physical memory in the two graphical components."
LastUpdated: 2026-12-17T17:44:39.665636826-05:00
WhatFor: "Track the experiment and evidence."
WhenToUse: "Start here before changing Chromium memory allocation."
---

# Sparse backing for Chromium memory pools on Genode

Web and Folio each own a physical 512 MiB RAM dataspace in the aligned build. The [analysis and implementation guide](design-doc/01-measuring-and-backing-partitionalloc-on-sel4.md) explains how to keep the same PartitionAlloc layout while mapping only accessible pages. The [diary](reference/01-implementation-diary.md) records the experiments, failures and commits.

- [Genode libc import inventory](sources/libc-imports.txt)
- [Native seL4 pressure test and replay](scripts/02-region-map/README.md)
- [Measured checkpoints](scripts/02-region-map/trace.txt)
- [Parent roadmap and acceptance run](../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md)
- [Task list](tasks.md) and [changelog](changelog.md)
