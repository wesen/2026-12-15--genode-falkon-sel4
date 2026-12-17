---
Title: Implementation diary
Ticket: GENODE-010
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Investigation, implementation and validation history."
LastUpdated: 2026-12-17T13:55:35.019119339-05:00
WhatFor: "Save a real public page through trusted browser controls and verify the collection"
WhenToUse: "When investigating a change or repeating an experiment."
---

# Implementation diary

Follow the [project request and initial evidence](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content) and [milestone design](../design-doc/01-website-trials-and-recovery-experiments.md). The ticket records implementation outcomes separately from the proposed design.

## Step 1: Measure a wider guest and specify the browser offer

I needed to show a live page, a note and two independent clients at once. I tested a larger VGA mode before assigning coordinates or introducing another layout. Then I tested the pinned Chromium interfaces required to obtain one page's metadata.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Present real browsing and a surviving trusted local service together in the integrated run.

**Inferred user intent** — Compare the page with the saved entry and keep the local console useful while browsing.

**Commit (code)** — Design and guest probes only. The earlier aligned image used `2459c928bc5c10c58f527d6b1e7465a46af65cd9`.

### What I did

- Started `wide01` under KVM with `-device VGA,xres=1920,yres=1080`, read the boot log and inspected the output dimensions. Used the existing browser syntax probe to compile the exact title, GURL and JSON calls. Specified the two-step review operation.

### Why

- A full-size page and a simultaneous local collection need more horizontal area than the 1024-pixel reference guest. A single new producer must not become a second store writer.

### What worked

- The loader and the running framebuffer driver both selected 1920 × 1080, pitch 7680. QEMU's full capture had identical dimensions. The Chromium syntax probe passed using its independent compiler flags plus generated headers for syntax only.

### What didn't work

- The standalone GUI policy would leave no focus path for another independent client. An attempt to express site data inside a concatenated JSON record would let malformed external data interfere with interpreting the trusted session label.

### What I learned

- The existing window manager, native Report service and graphical editor each already implement a required part. The remaining code is the trusted action, the path between clients and the review UI.

### What was tricky to build

- The two GN builds have different compile definitions. An early executable cannot establish the final closure. The full-screen standalone application has different available width from the two-window image.

### What warrants a second pair of eyes

- Review the [design](../design-doc/01-website-trials-and-recovery-experiments.md) with attention to explicit action, driver measurements, authority and how incoming proposals interact with unsaved drafts.

### What should be done in the future

- Implement the toolbar and bounded report, adjust the layout at the measured width and test that external data never submits an operation on its own.

### Code review instructions

- Inspect [the probe output](../sources/display-and-api.txt) and rerun the C++ syntax check with `GENODE-009/scripts/01-browser-syntax.py`. Confirm that the aggregate layout width equals the boot pitch divided by the pixel size.

### Technical details

- The discovery process requested 16 MiB for the boot framebuffer. Its own estimate was 9,124 KiB for this mode. This is a separate measurement from a window's PD RAM sample.
