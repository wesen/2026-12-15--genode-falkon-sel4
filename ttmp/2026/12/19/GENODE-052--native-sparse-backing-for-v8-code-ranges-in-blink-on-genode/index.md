---
Title: Native sparse backing for V8 code ranges in Blink on Genode
Ticket: GENODE-052
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Keep the V8 code interval while measuring and reducing its RAM cost.
LastUpdated: 2026-12-19T17:24:23.979292426-05:00
WhatFor: Understand and reproduce explicit commitment in a Blink view.
WhenToUse: Working on executable memory and its guest measurements.
---

# Native sparse backing for V8 code ranges in Blink on Genode

Measure physical backing for executable memory in the x86-64 Atlas desktop.

- [Intern guide](design-doc/01-implementing-sparse-executable-memory-for-v8-on-sculpt.md)
- [Measured results and technical report](design-doc/02-how-six-blink-windows-use-2-5-mib-of-ram-for-384-mib-of-v8-code-space.md)
- [Executable memory on Tap](https://apps.slop.f.scapegoat.dev/sculpt-mem/#/b/sparse-code)
- [Allocation stacks and the ELF sharing investigation](design-doc/03-tracing-blink-allocation-requests-to-source-lines.md)
- [Tap allocation call sites](https://apps.slop.f.scapegoat.dev/sculpt-mem/#/b/allocation-stacks)
- [Diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Scripts](scripts/)
- [Measurements](sources/)
