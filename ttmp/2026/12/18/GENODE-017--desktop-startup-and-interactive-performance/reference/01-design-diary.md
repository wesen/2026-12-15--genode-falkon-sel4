---
Title: Design diary
Ticket: GENODE-017
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Locate and reduce launch, memory and presentation costs with controlled guest measurements."
LastUpdated: 2026-12-18T16:12:07.040606933-05:00
WhatFor: ""
WhenToUse: ""
---

# Design diary

## Step 1: Tracing launch latency from file reads to visible frames

A file transfer needs a trace that survives asynchronous scheduling. Comparing normal and half packet sizes reveals which explanations the existing data can support.

### Prompt Context

**User prompt (verbatim)**

> ok, let's create and create the design docs for 016 - 018.
>
> Then I would like to add 019 - replace the window manager itself with a blink/chromium derived render process that can like "mount" other apps rendering as if they were iframes, so that we can specify window manager chrome and behavior just in normal html / css / js (see for example https://site.slop.yolo.scapegoat.dev/catalog/desktop/ )

**Assistant interpretation** — Locate and reduce launch, memory and presentation costs with controlled guest measurements.

**Inferred user intent** — Give a new contributor a concrete starting point and testable completion criteria.

### Evidence and commits

- Reviewed the Genode source pinned at d5a3460 in the research repository at 0da14ab.
- Python 3 ran scripts/01-costs.py. The two normal cases measured 16.36 and 35.70 ms per reply while both half-size cases were between them. The device ratios in the half-size trials were 1.890.
- The design, probe and result are versioned together.

### Noteworthy decisions or failures

The existing counters cannot isolate file server time or attribute concurrent device reads to the browser. I retained them as context and specified the missing trace joins. No new guest timings are claimed.

### Remaining requirements and next action

Start x4n0 by recording the actual deployed file-system route for web_browser.
