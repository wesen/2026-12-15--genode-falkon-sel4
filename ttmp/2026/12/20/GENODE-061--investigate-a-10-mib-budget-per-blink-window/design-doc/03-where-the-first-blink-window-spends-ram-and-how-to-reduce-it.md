---
Title: Where the first Blink window spends RAM and how to reduce it
Ticket: GENODE-061
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Distinguish the cost of launching a process from starting Blink, executing a script and displaying a tile."
LastUpdated: 2026-12-20T15:08:07.715403693-05:00
WhatFor: ""
WhenToUse: ""
---

# Where the first Blink window spends RAM and how to reduce it

## Measurement question

Where does the 21.29 MiB used by a nearly empty window first appear? Process creation, renderer initialization and choosing a window size are three different events. The last sample from Fleet combines them.

The supported case is the x86-64 base-hw desktop in GENODE-060's `mem62.img` under two-vCPU KVM, using the packaged local Tasks view from GENODE-061. The two primary controls are an empty body with a single expression and a fully interactive Tasks window. A separate static experiment will omit the expression. Each run starts from a fresh copy of the image. The initial client surface measures 800 × 768. Atlas subsequently lays out a 952 × 1023 tile.

## Experiment

Record the child's own `env.pd().stats().ram.used.value` before libc initialization and after constructors. Add measurements at the renderer's own calls that initialize ICU, Blink and V8, create the page, install the HTML and paint. Cross-check with Fleet's independent report of the displayed client. Separate allocator capacity from occupancy, and report residual costs explicitly.

The simpler alternative was to use differences between the existing late samples for two documents. That answers how content changes the charge. Every sample already includes the cost we need to isolate. A diagnostic image provides observations during startup and keeps the normal launcher intact.

The reductions must run under the same layout as their control. Check image hashes and application replies. Record changes to the scope of a control explicitly, including script support, typeface selection and the work required at paint time.
