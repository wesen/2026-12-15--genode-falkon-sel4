---
Title: Measure zeroing and defer private page allocation in Blink
Ticket: GENODE-056
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T19:33:23.48202766-05:00
WhatFor: ""
WhenToUse: ""
---

# Measure zeroing and defer private page allocation in Blink

The [intern guide](design-doc/01-from-ram-grants-to-demand-paging-in-a-blink-window.md) explains the lifetime of a private page. The [diary](reference/01-implementation-diary.md) records the builds and evidence. See scripts for the private core, controlled guest and replay.

## Findings

Both desktop pairs saved memory. The six windows used 22.80 MiB less in the first comparison and 25.31 MiB less after reversing the order. The selected FFmpeg pages remained unbacked. A fully accessed 17-page range was slower under demand paging. The pager is experimental.

Read [the full report](design-doc/02-what-happens-on-the-first-access-to-a-blink-data-page.md) or inspect [First touch in Tap](https://apps.slop.f.scapegoat.dev/sculpt-mem/#/b/first-touch). Run `python3 -B scripts/08-verify.py` here to recompute all five grant histories. The [public lab](https://github.com/wesen/sculpt-lab/tree/d1a0afb/ttmp/2026/12/19/GENODE-056--measure-zeroing-and-defer-private-page-allocation-in-blink) includes the aggregate evidence and screenshots.
