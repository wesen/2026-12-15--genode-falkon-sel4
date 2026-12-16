---
Title: Run Falkon on Sculpt OS and seL4
Ticket: GENODE-001
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Compare Genode kernels and verify Falkon on x86-64 QEMU."
LastUpdated: 2026-12-16T09:02:16.907889933-05:00
WhatFor: ""
WhenToUse: ""
---

# Run Falkon on Sculpt OS and seL4

**Paused after image assembly and guest startup.** The base-hw guest reached Falkon initialization. The seL4 guest started Genode but showed a black screen. Neither guest has a verified page-rendering result.

Read the [design](design-doc/01-booting-sculpt-with-falkon-on-sel4.md) for the system boundary and the [diary](reference/01-investigation-diary.md) for reproduction commands, failures and the handoff. Track work in [tasks](tasks.md) and [changelog](changelog.md).

The repository name uses the requested December 15 prefix. The ticket records the December 16 investigation date.
