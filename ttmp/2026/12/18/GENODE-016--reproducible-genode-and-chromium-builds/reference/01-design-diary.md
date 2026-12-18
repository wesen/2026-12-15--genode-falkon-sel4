---
Title: Design diary
Ticket: GENODE-016
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Recover the desktop from a fresh checkout and make incremental builds inspectable."
LastUpdated: 2026-12-18T16:12:00.362609046-05:00
WhatFor: ""
WhenToUse: ""
---

# Design diary

## Step 1: Rebuilding the desktop from pinned sources

A checkout that can reproduce the earlier application link must supply every referenced thin archive member. We can test independence by excluding the old output tree while retaining the pinned source archive.

### Prompt Context

**User prompt (verbatim)**

> ok, let's create and create the design docs for 016 - 018.
>
> Then I would like to add 019 - replace the window manager itself with a blink/chromium derived render process that can like "mount" other apps rendering as if they were iframes, so that we can specify window manager chrome and behavior just in normal html / css / js (see for example https://site.slop.yolo.scapegoat.dev/catalog/desktop/ )

**Assistant interpretation** — Recover the desktop from a fresh checkout and make incremental builds inspectable.

**Inferred user intent** — Give a new contributor a concrete starting point and testable completion criteria.

### Evidence and commits

- Reviewed the Genode source pinned at d5a3460 in the research repository at 0da14ab.
- Python 3 ran scripts/01-inputs.py against the tracked GENODE-015 inventory. It identified 8,372 indirect object paths and 9,739,081,232 bytes in addition to the direct inputs.
- The design, probe and result are versioned together.

### Noteworthy decisions or failures

The two target wrappers can rewrite one GN output with different flags. The design requires a shared configuration and a clean-link audit. No clean engine rebuild ran.

### Remaining requirements and next action

Start 89ca with the existing source manifests and the generated link inputs.
