---
Title: Attributing memory across Genode, Blink and V8 in the Fleet profiler
Ticket: GENODE-051
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Measure Fleet RAM and distinguish native backing from engine and allocator counters.
LastUpdated: 2026-12-19T15:32:17.895138707-05:00
WhatFor: Explain the private cost of a window and inspect recorded allocation evidence.
WhenToUse: Use when measuring memory across Fleet launches and shutdowns.
---

# Attributing memory across Genode, Blink and V8 in the Fleet profiler

Measure Fleet RAM and distinguish native backing from engine and allocator counters.

- [Intern guide](design-doc/01-measuring-the-memory-cost-of-a-blink-window-from-genode-to-v8.md)
- [Paired measurements and technical report](design-doc/02-tracing-a-64-mib-allocation-from-blink-to-genode.md)
- [Implementation diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Changelog](changelog.md)

- [Measurements](sources/)
- [Probe sources](scripts/)
