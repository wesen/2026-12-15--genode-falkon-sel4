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

## Step 2: Mount a live Genode client at the measured Notes rectangle

A browser can describe where an application should appear. A separate GUI client still has to own the pixels and receive the correct local events. This experiment exercises the actual window registry, compositor and input path with the shell framebuffer held constant.

### Prompt Context

**User prompt (verbatim)**

> ok

This followed the proposal to start GENODE-016 and test one native mount independently in GENODE-019.

**Assistant interpretation** — Test the smallest live handoff before integrating the full Chromium shell.

**Inferred user intent** — Determine whether declarative placement can preserve independent application rendering and input.

**Commit (code)** — `d05ba4d`

### What I did

- Exported the first Notes body rectangle from the existing host Chrome fixture before its overlap and resize tests. Generated a header under `sources/local`. Built `mount_client`, `mount_shell` and `mount_observe` from source and packaged them with the stock base-hw PC, init, timer, wm, report_rom and Nitpicker components.
- The shell uses separate layouter and decorator sessions. It reads the authorized label and area from `window_list`, uses the actual window ID as the decorator view title, then sends Geometry and Front. The observer submits input with Event and checks the composed XRGB image via Capture.

### Why

- An ordinary view can resemble a successful import. Only the client writes the counter-dependent color. A full-frame comparison and client input logs distinguish a live mount from a placeholder.

### What worked

- Host Chrome measured a 352 × 234 body at (26, 66) on a 640 × 420 desktop. The registry issued ID 1 to `mount_client -> decorator`. The session suffix alone conferred no decorator role. A click at (143, 65) produced no client press. All three clicks at (143, 124) arrived at (117, 58).
- The client changed the color twice, then destroyed the view. The observer checked 268,800 pixels per state across four states, including the restored shell. The final trace records the registry removal and `MOUNT19 PASS`. The test harness stopped QEMU.

### What didn't work

- The first header used anonymous enums. Conditional arithmetic failed under `-Werror`, and Genode logging expected a printable type. An intermediate cast also missed a parenthesis. Changed the header to integer constants.
- Run `test19a` passed pixel checks but init reported `illegal announcement of service "Report"` and `"ROM"` for wm. Declared both services, made serial errors fatal, added the outside click and reran as `test19b`. The final boot had no errors.

### What I learned

- Stock wm already supports identity-based content association. The shell never needs a mapping of the client framebuffer. This is a single integral slot test. Blink did not execute in the guest.

### What was tricky to build

- The real identity appears after application registration. The shell subscribes before reading the current list, guards against duplicate reports and waits for the registry entry to disappear. The observer independently waits for the original background.

### What warrants a second pair of eyes

- The single-window test does not cover identity reuse or arbitrary stacking. The guest uses a flat background and an externally measured DOM rectangle. A live shell will need frame-consistent geometry and chrome.

### What should be done in the future

- For b2w2, move DOM measurement into the guest Blink renderer. Repeat with overlapping clients, raised windows and a menu crossing a client. Keep the physical input route separate from the shell’s layout policy.

### Code review instructions

- From the Genode source root in tmux run `bash "$u/03-native/build.sh"` and then `flock /tmp/genode15-qemu.lock python3 "$u/03-native/boot.py" fresh-tag`, where `u` is this ticket’s absolute scripts directory. Each run needs an unused tag. Inspect `run/mount19.run` and compare the [serial record](../sources/mount19.serial) with the observer assertions.

### Technical details

- QEMU 8.2.2, KVM, two vCPUs, 8 GiB memfd. The 14,852 KiB image had SHA-256 `9d09b37855f8e30ac705a50cc0078a3abaffcc1d9311f510511eb82f7a9b0ded`. The serial excerpt removes carriage returns, blank lines and trailing spaces. No changes were made to the regular desktop image.
