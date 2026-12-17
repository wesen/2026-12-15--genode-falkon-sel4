---
Title: Implementation diary
Ticket: GENODE-011
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Implementation decisions and validation history."
LastUpdated: 2026-12-17T17:10:45.635052713-05:00
WhatFor: "Record the guest evidence and failure analysis."
WhenToUse: "When interpreting a test or reviewing a change."
---

# Implementation diary

## Step 1: Verify the separate Content path before adding a visible window

The [native Content experiment](../../GENODE-009--a-qt-free-chromium-browser-for-genode/sources/07-native-renderer.md) reached a result that warrants its own integration milestone. A browser and renderer in separate Genode protection domains committed a document. The renderer evaluated a layout query and the browser received the expected title. A second guest showed the return of pixels before and after an injected mouse event.

This ticket covers the work between that measurement and a visible desktop window. The early tests are diagnostic links using our earlier source-built Chromium objects with the toolkit ABI. They do not complete the independent GN build.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Make the browser and the site separate native programs and verify that the actual Content launch, renderer execution and Viz paint cross the boundary.

**Inferred user intent** — Allow a browser to coexist with trusted JavaScript services without giving a website their direct GUI, storage or service interfaces.

**Commit (code)** — Genode `32ae6e924ff85db3734bed60647d3bba430f3e9f`. Linked inputs, alternate experiments and intermediate failures are recorded with GENODE-009.

### What I did

- Reviewed the frozen worker, renderer command-line handoff, native transport and observer in `repos/gems/experiments/mojo_renderer`. Re-read the two raw traces, checked the source of the expected geometry and retained a compact serial record.

### Why

- An isolated V8 service or two copies of an HTML window would not prove that Chromium assigned a document to its own child or forwarded a mouse event there.

### What worked

- The first scripted test returned the title `Genode split 137` in 343,064 ms including software-emulated boot. The interactive run took 334,581 ms. It transferred a 274 × 274 ARGB frame, measured the red cell, forwarded mouse press and release, then observed a blue cell with an unchanged white control. [Trace](../sources/split-pixels.txt).

### What didn't work

- The first committing run disconnected on a file-descriptor attachment. The Fontconfig path now opens the read-only fonts mounted in each protection domain. The first attempt to stage the patches also failed Git whitespace checks on unified diff context. I regenerated all 16 with zero context and checked their applied bytes.

### What I learned

- Choosing a single renderer and two read-only font mounts gives a precise test of the transport. There is no general descriptor passing facility in this experiment.

### What was tricky to build

- The platform ABI must remain consistent with earlier objects. Four type size probes and private replacements of selected archive members kept the test scoped. Browser and renderer roles each need an entrypoint that remains available for Genode calls while Content runs.

### What warrants a second pair of eyes

- Inspect the broker's grant lifetime, validation of launch arguments, frame dimensions and capability staging. The source-specific font selection requires a full-image check.

### What should be done in the future

- Supply a GUI, system clock and network to the broker under a nested Sculpt runtime, then verify the primary page, same-origin navigation and the result of a different origin request.

### Code review instructions

- Use the [design](../design-doc/01-isolating-a-visible-chromium-renderer-on-sculpt.md) to follow the lifecycle. In the original browser ticket inspect `sources/renderer-19.log` and `sources/renderer-21.log` locally and compare the filtered records. Remove the repaint line in a temporary copy to check that the verifier rejects it.

### Technical details

- The target has two named PDs. Chromium's browser sees PID 1 and the launch protocol binds PID 2 to the registered renderer. The first body cell is 135 CSS pixels plus two borders. The second white cell prevents treating a uniformly cleared surface as a successful event. The test still explicitly disables Chromium's POSIX sandbox.
