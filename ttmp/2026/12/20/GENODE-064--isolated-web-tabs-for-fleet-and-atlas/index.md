---
Title: Isolated web tabs for Fleet and Atlas
Ticket: GENODE-064
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Build and test Chromium tabs with separate renderer domains on the Fleet desktop.
LastUpdated: 2026-12-21T19:48:12.601842244-05:00
WhatFor: Implement the browser service and record public website compatibility.
WhenToUse: When changing the public browser or investigating desktop web behavior.
---

# Isolated web tabs for Fleet and Atlas

## Overview

Integrate public browsing with the Fleet image and measure what works on Amazon, YouTube and The New York Times. The [intern guide](design-doc/01-a-browser-service-for-fleet-and-atlas.md) explains the architecture, trust boundaries, build and test procedure. The [diary](reference/01-investigation-diary.md) records the work and the [task list](tasks.md) tracks acceptance.


## Delivered build

See the [compatibility report and run instructions](reference/02-browser-compatibility-and-reproduction-notes.md) for the guest measurements, support limits and the command to launch the saved image. The [Genode feature branch](https://github.com/wesen/genode-sculpt/tree/genode-064-tabs) contains the implementation. The [gallery](https://apps.slop.f.scapegoat.dev/atlas-shots) shows earlier controls at steps 064.3–064.5 and the source build at 064.6–064.10.
