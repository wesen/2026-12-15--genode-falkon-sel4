---
Title: Design diary
Ticket: GENODE-018
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Define a JavaScript app package and a capability-based connection between its service and its views."
LastUpdated: 2026-12-18T16:12:13.463545452-05:00
WhatFor: ""
WhenToUse: ""
---

# Design diary

## Step 1: Running a headless V8 service with optional Chromium views

Folio already has two halves of the application model. The design separates the shared source module from the two independent heaps and makes the service the single writer.

### Prompt Context

**User prompt (verbatim)**

> ok, let's create and create the design docs for 016 - 018.
>
> Then I would like to add 019 - replace the window manager itself with a blink/chromium derived render process that can like "mount" other apps rendering as if they were iframes, so that we can specify window manager chrome and behavior just in normal html / css / js (see for example https://site.slop.yolo.scapegoat.dev/catalog/desktop/ )

**Assistant interpretation** — Define a JavaScript app package and a capability-based connection between its service and its views.

**Inferred user intent** — Give a new contributor a concrete starting point and testable completion criteria.

### Evidence and commits

- Reviewed the Genode source pinned at d5a3460 in the research repository at 0da14ab.
- Node ran scripts/01-envelope.mjs against the checked-in protocol. Six boundary cases verified the 4,096-byte envelope including its terminator. The astral text case failed the size check at 2,076 UTF-16 code units.
- The design, probe and result are versioned together.

### Noteworthy decisions or failures

A JavaScript length check would accept that oversized message. The proposed service also checks its resulting state with space for a future acknowledgment. No Notes runtime was built.

### Remaining requirements and next action

Start ijc8 by packaging the headless reducer and running a trusted test writer.
