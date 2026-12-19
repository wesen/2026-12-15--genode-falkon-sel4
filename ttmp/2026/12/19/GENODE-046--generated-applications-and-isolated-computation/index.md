---
Title: Generated applications and isolated computation
Ticket: GENODE-046
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Separate Blink previews, disposable V8 tasks and Relay export support on Sculpt.
LastUpdated: 2026-12-19T14:12:14.662879363-05:00
WhatFor: ""
WhenToUse: ""
---

# Generated applications and isolated computation

## Overview

Run self-contained generated applications and short calculations in dedicated Genode children while preserving the original Relay source, versions, approval modes and export functions.

- [Intern guide](design-doc/01-intern-guide-to-generated-applications-and-isolated-computation.md)
- [Investigation diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Changelog](changelog.md)

## Results

The [illustrated technical report](design-doc/02-running-a-generated-application-in-its-own-sculpt-window.md) follows a self-contained application through versioning, display, event delivery and retirement. It covers the original host-browser control, a failed binary conversion on the first guest and a successful revision readback on the second guest.

- [Host fixture results](sources/host-test.txt)
- [First integrated boot](sources/guest-r3.txt)
- [Post-fix boot](sources/guest-r4.txt)
- [Preview at 09:00](sources/genode-046-preview.png) and [the same window at 10:00](sources/genode-046-next.png)
- [Graph policy and timeout test](scripts/manager.mjs)
- [Staged page integration](scripts/browser.mjs)
- [Guest diagnostic](scripts/probe.js) and [fixed program source](scripts/observatory.html)

The vault report is in `Research/2026/12/19/ARTICLE - GENODE-046 - Running a generated application in its own Sculpt window.md`.
