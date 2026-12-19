---
Title: Renderer sharing and selective presentation
Ticket: GENODE-041
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Measure isolated Blink clients and their output to the Genode GUI.
LastUpdated: 2026-12-18T21:52:50.751054693-05:00
WhatFor: ""
WhenToUse: ""
---

# Renderer sharing and selective presentation

Measure whether smaller PartitionAlloc backing units save enough memory to support a private Blink raster surface and selective framebuffer updates while preserving independent clients.

- [Intern guide](design-doc/01-intern-guide-to-renderer-sharing-and-selective-presentation.md)
- [Measured guest results and complete technical report](design-doc/02-measuring-private-memory-and-framebuffer-writes-in-five-blink-windows-on-sculpt.md)
- [Implementation diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Changelog](changelog.md)
