---
Title: Design diary
Ticket: GENODE-019
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Use HTML, CSS and JavaScript to control desktop layout, window chrome and interaction while retaining independent applications."
LastUpdated: 2026-12-18T16:12:19.907626115-05:00
WhatFor: ""
WhenToUse: ""
---

# Design diary

## Step 1: Mounting live application views inside a Chromium desktop

I traced the catalog desktop and Sculpt's real decorator path. A DOM slot can identify a native view without handing the shell the client's framebuffer. The design replaces layout policy and rendering, with native code responsible for checking and presenting the result.

### Prompt Context

**User prompt (verbatim)**

> ok, let's create and create the design docs for 016 - 018.
>
> Then I would like to add 019 - replace the window manager itself with a blink/chromium derived render process that can like "mount" other apps rendering as if they were iframes, so that we can specify window manager chrome and behavior just in normal html / css / js (see for example https://site.slop.yolo.scapegoat.dev/catalog/desktop/ )

**Assistant interpretation** — Use HTML, CSS and JavaScript to control desktop layout, window chrome and interaction while retaining independent applications.

**Inferred user intent** — Give a new contributor a concrete starting point and testable completion criteria.

### Evidence and commits

- Reviewed the Genode source pinned at d5a3460 in the research repository at 0da14ab.
- Read the linked site's HTML and JS with curl. Google Chrome 138 ran scripts/02-measure.sh. All 173 geometry cells matched in the ordered model. The flat model misclassified five cells across two states.
- The design, probe and result are versioned together.

### Noteworthy decisions or failures

web.run could not open the page. Sandboxed curl reported ‘Could not resolve host’. The approved read succeeded. Python could not import playwright. A first headless Chrome probe hit ‘setsockopt: Operation not permitted’. An approved headless run with a private profile returned the expected test DOM. These results measure host geometry only.

### Remaining requirements and next action

Start je74 with a regular client and a real window_list entry. Verify an app can keep changing its pixels while shell painting is paused.

## Step 2: Reconcile layout, input and build dependencies

Review of the actual GUI and Blink code identified two distinct acknowledgments. The renderer must submit geometry for the pixels it just painted. A separate client has to acknowledge a real size change before its new dimensions can be used. The guide now describes both boundaries.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Define a window manager that can host an independently updating application and support a CSS-only change to its chrome.

**Inferred user intent** — Preserve application isolation while making desktop policy editable from JavaScript.

### Evidence and commits

- The first three guides and probes are in a307a71. Their task identifiers and source links were checked alongside the desktop guide.
- The second Chrome run matched the recorded CSV byte for byte. The other three probes reproduced their committed results.
- All four docmgr doctor checks passed. All twelve implementation tasks appear in the guides. The repository check resolved 93 relative links and 22 related source and evidence paths.

### Noteworthy decisions or failures

- The regular Web client currently checks the window signal for closure. The plan adds actual viewport negotiation and retains the last acknowledged bounds during drag.
- A dummy decorator input session and synthetic click observations affect where the shell must receive events. The native component will distinguish these from client input.

### Remaining requirements and next action

No guest policy has changed. Prove the association, pointer translation and independent repaint in je74 before replacing either desktop component.
