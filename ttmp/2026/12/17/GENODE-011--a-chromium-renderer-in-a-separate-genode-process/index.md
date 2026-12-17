---
Title: A Chromium renderer in a separate Genode process
Ticket: GENODE-011
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Isolate renderer execution and verify on-screen browser input on Sculpt."
LastUpdated: 2026-12-17T17:10:43.295999418-05:00
WhatFor: "Track the independent Content renderer and its integration."
WhenToUse: "Review the boundary between the browser and an Internet document."
---

# A Chromium renderer in a separate Genode process

The [roadmap](../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md) calls for a native Chromium desktop with independent application services. This milestone starts at the point where the native Content test first produced a different image after a mouse event in a separate renderer.

Read the [design](design-doc/01-isolating-a-visible-chromium-renderer-on-sculpt.md), [implementation diary](reference/01-implementation-diary.md), [tasks](tasks.md), [changelog](changelog.md) and [local paint evidence](sources/split-pixels.txt).

## Completion criteria

- Trace a layout measurement and an input-dependent repaint across two protection domains.
- Connect a visible browser and isolated renderer to Sculpt with verified routing.
- Measure public page navigation, process lifetime and limits under the same image.
- Publish the chapter with evidence and revision-pinned sources.
