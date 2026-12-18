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

## Step 2b: Mount a live Genode client at the measured Notes rectangle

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

## Step 3: Compile a privileged desktop session and a Blink shell

The previous experiment used a rectangle measured on the host. The new Atlas package computes all layer positions in a guest-local document. A separate native client, Sketch, provides a resizable surface for testing. This checkpoint covers compilation and host layout behavior. The image was still packaging at commit time.

### Prompt Context

**User prompt (verbatim)**

> ok, build 019, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Additional user prompt (verbatim)**

> then when done,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement the design and validate it on the development desktop. Publish a technical account after obtaining guest evidence.

**Inferred user intent** — Make the chrome editable in ordinary web technology while keeping independent application sessions.

**Commit (code)** — Genode `eced5fe` and `325223a`

### What I did

- Factored the existing decorator association into `_mount`. The exact shell policy selects a private meaning of `associate(id, invalid_cap)`. Checked result codes prevent fallback to a decoration on a stale ID. High view IDs are for chrome. Lower IDs incorporate the allocation epoch. Added desktop focus handling and corrected layouter teardown.
- Reused `genode.publish`, `genode.request` and `blink_state` instead of rebuilding Blink to add bindings. Extracted shared input translation. Implemented the Atlas document in React, TypeScript and Redux Toolkit. `flushSync` completes layout before exporting a full scene as Genode hierarchical data. No asynchronous network queries are involved.
- Added Sketch, the Atlas PC definition, package staging and readback. Prepared a private build area in `/dev/shm/desk19`.

### Why

- The 016 compile has its own tree. The previous thin `libdocument.a` referenced 10,376 existing object members and let the shell use a separate link. The stock wm already translates input and preserves client view ownership.

### What worked

- `bash "$u/04-build.sh" host` linked the 135,272,304-byte ELF. `bash "$u/04-build.sh" ui` completed type checking. `node test.mjs` in the UI directory passed measured geometry, search, drag, minimize, restore, resize, removal and replacement identity in host Chrome.

### What didn't work

- `bash "$u/04-build.sh" wm` failed with `decltype cannot resolve address of overloaded function` in Id_space lookup. A typed Content_view_ref lambda fixed it. Sketch also reported `abs was not declared in this scope` and a pointer member warning. Use coordinate differences and fetch the mapping through an accessor. `host` failed with `call of overloaded ‘strcmp(const char*&, const char [4])’ is ambiguous`. Qualified the standard function.
- `node test.mjs` expected focus 9 and saw focus 0. Enter both selected Sketch and reactivated the focused menu button. Preventing the default while handling menu keys fixed it.
- The first staging attempt reported `incomplete or missing archives` for sketch and html_wm. Added source paths. `bash "$u/05-pack.sh"` then reported `missing file .../depot/lab/src/html_wm/local/used_apis`. Supplied the WM API list from the pinned release and the native client list from the GUI example.

### What I learned

- The earlier geometry and input tests can be retained. Native mount identity is independent of the CSS implementation. The private trusted document only needs a serial, bounded rectangles and known application names.

### What was tricky to build

- The decorator receives a dummy input session. Its real input stream goes to the layouter session. The shell opens both roles and paints only after returning from input dispatch. An app body must appear in the same paint order as opaque shell slices.

### What warrants a second pair of eyes

- Check privilege selection, the command issued after a close and the guest focus domain. The native broker consumes a typed ID through an existing RPC. Only the exact private session may use it.

### What should be done in the future

- Boot and inspect the image, compare order at overlapping rectangles, exercise resizing and capture screenshots. Preserve remaining differences from the long-term plan.

### Code review instructions

- Read `desktop_shell/src/app/desktop_shell/main.cc` and `ui/main.tsx` as a pair. Compare `wm/decorator_gui.h` and `wm/window_registry.h` to `fe65bf6`. Use `scripts/04-build.sh` with `wm`, `host` and `ui`, then `05-pack.sh` from the prepared checkout.

### Technical details

- The PC display is 1920 × 1080 with no scaling. The shell has no NIC. The independent browser retains its existing network route. The new image uses the existing desktop packages and an additional shell link, with a larger ROM budget. It is independent of the ongoing clean graph.

## Step 4: Boot three independent clients and verify the compositor boundary

The launcher painted on the very first Atlas boot, but no application occupied a slot. Serial evidence distinguished an identity mismatch from a failed import. The next images produced a live desktop and exposed a second distinction between application clicks and decoration input.

### Prompt Context

See Step 3 for the original implementation and report requests.

**Assistant interpretation** — Verify the guest output and qualify the actual input path.

**Inferred user intent** — Keep existing clients independently usable while HTML controls presentation.

**Commit (code)** — Genode `9df0171` and `9cc350f`. Build harness started in parent `37b9137`.

### What I did

- Ran `bash "$u/05-pack.sh"` followed by `bash "$u/06-boot.sh" atlasb`. The packer read back 28 ELF files. Compared actual GUI labels with package identity and inspected the native client config route. Used `07-refresh.sh` to verify each replacement on a copy of the ext2 volume.
- Recorded `atlasc` with both Blink and Chromium clients, then `atlasd` with Sketch as well. Replayed relative pointer events from the QEMU monitor. The exact movements are encoded in `09-replay.py`.

### Why

- The display alone cannot tell whether a body is live. Drawing, independent navigation, focus changes, window-list transitions and pixel checks all provide different evidence.

### What worked

- `atlasc` loaded https://example.org/ with HTTP 200, committed=1, net=0. Missing glyphs remained in the multilingual text. `atlasd` reported the shell and all three registered applications. The launcher filtered Sketch and restored it with Enter. The client independently acknowledged 698 × 441 and retained ink across minimize and restore. Dragging its origin to (−150, 284) placed the menu above a clipped canvas. A click at (100, 500) delivered (250, 216) and Delete cleared Sketch. Its close request produced exit 0, a fresh registry and two remaining clients.

### What didn't work

- The first run logged `DESK registered browser -> id=2 1024x992` and `DESK frame=2 registry=2 focus=0 layers=1`. The expected label lacked the final arrow. `pad` also logged `stop because parent denied ROM-session: label="config"`. Exact deployment labels and an inline config fixed this.
- Packing while relinking yielded `depot/lab/bin/x86_64/desktop_shell/local/desktop_shell: FAILED` in the readback check. That image was used only as a base for explicit payload replacement. Serialized the final relink and full pack.
- A large unsegmented negative pointer motion did not reset the PS/2 position predictably. Saturated event steps now reproduce positions. An ordinary application click also produced a synthetic layout click, which could act on a different control after a concurrent layout. In the final profile the WM reports the active handle instead.

### What I learned

- The shell can fold an activation observation into its next registry snapshot and keep keyboard text within the current target. Cursor motion is accelerated by Sculpt before the host GUI sees it. Pixel-exact test actions have to account for that curve.

### What was tricky to build

- The nominal client label is distinct from the value of the session label in a GUI request. Do not accept a prefix for privileged roles. The exact session policy was retained. The compositor maps a slice using the negative source origin. A clipped client also needs its true unclipped origin in wm for input.

### What warrants a second pair of eyes

- Check heartbeat behavior, control of the global menu key, clearing of stale associations and the assumptions behind capture timing. One web page rendered incomplete font coverage.

### What should be done in the future

- Use the same fixture for stock and Atlas timing. Test a CSS-only change and blocked entrypoints in private images. Keep unmodified boot artifacts separate.

### Code review instructions

- Inspect `sources/mount19-qualified.serial`, the screenshot sequence and the profile in `sculpt/option/atlas_wm`. Compare the application input branch in `wm/gui.h` to the legacy branch.

### Technical details

- `test19q` built the modified server in the small native test. It requested an unfunded buffer, retried via the normal connection, attempted a duplicate mount, queued the command buffer capacity of 64 entries, placed the client after rollover and finally attempted a retired handle. The expected rejections and all four pixel checks passed.

## Step 5: Distinguish successful presentation, interrupted execution and replacement

I tested the verified image and two disposable variants. The most important qualification result was the difference between an unresponsive shell and an unresponsive application. A replacement application got a fresh identity. A replacement shell rebuilt its scene using the surviving clients.

The stock comparison caught an error in the way I drove the guest. I kept the bad run out of the measurements and required fresh navigation evidence before accepting the image hashes.

### Prompt Context

See Step 3 for the implementation request. Follow-up questions were “what is Atlas?” and “do you have screenshots already?”

**Assistant interpretation** — Test the working desktop in QEMU and preserve inspectable proof of the results.

**Inferred user intent** — Evaluate independent rendering, input ownership and recovery with both screenshots and native event records.

**Commit (code)** — Genode `9cc350f6f4`, research `f4bfd44` plus the trial scripts and evidence in this step.

### What I did

- Booted `g19full` and `g19css` under `11-trials.sh`. Ran the final restart variant as `h19recovery`. Extracted events and 16 captures with `python3 -B scripts/13-evidence.py g19 stock19a atlas19c atlas19d stock19b --recovery h19` from the ticket directory. Checked the colors with Pillow and ran `bash -n` on the ticket shell scripts.

### Why

- A successful GUI boot cannot establish keyboard ownership, proper local coordinates, clipping, the lifetime of a mount or the behavior of a hung desktop.

### What worked

- Frame 9 showed the outline, Sketch accepted 699 × 441, frame 13 hid it, frame 14 restored it and frame 24 displayed the menu above two clients. Clicking the clipped body logged `SKETCH pen 250,216`. Delete cleared ink and closing removed the client by frame 27. Folio's header at (1400,60) changed from (40,89,78) to (112,63,81) with a CSS-only payload. Web remained (237,240,235).
- A blocked Sketch was replaced, ID 1 becoming 4. A nonreturning JS handler led to a second `DESK shell ready` and the same Folio 2 and Web 3 mounts. The new scene began at frame 1.

### What didn't work

- `atlas19a` typed the fixture URL in Folio. The original HTTP check accepted nav 0 and then no fixture pixels changed. I segmented pointer movement, required nav 1 and checked HTTP and RGB evidence again for every retained trial.
- In `g19recovery`, a 20-second Date.now loop returned and advanced frame 12 to 13, without a new shell ready marker. Repeated input was inconclusive. Stopped that replay and retained its first bounded-stall trace. Used a nonreturning JS loop in the disposable test only, with an external replay deadline and VM cleanup.

### What I learned

- Both profiles returned the same five viewport hashes on both boots. Readiness samples were 40.941 and 26.777 seconds for the original profile and 45.737 and 30.901 for Atlas. Compilation ran concurrently. This sample cannot isolate the shell's CPU cost.

### What was tricky to build

- Genode's heartbeat counts unanswered signals. The 20-second JS bound did not guarantee a restart. The evidence identifies replacement by reinitialization and client identities, without assuming a fixed wall-clock deadline.

### What warrants a second pair of eyes

- Review the screenshot sequence against `sources/full.serial`, especially the five transitions preceding the clipped click. Inspect the offscreen drag, focus after Escape, and the distinction between closing and stalling the client.

### What should be done in the future

- GENODE-017 should equalize storage location, host load and sampling across profiles and include the shell in per-component accounting. Add a forced exit during an active drag and dynamic browser resizing as separate cases.

### Code review instructions

- Compare `scripts/10-variants.sh` with `scripts/05-pack.sh`. No fault trigger belongs to the standard image. Check the compact event CSV against the five canvas operations in GENODE-015. Verify the stock comparison has a new HTTP response per guest.

### Technical details

- The profiles ran in order stock, Atlas, Atlas, stock under the QEMU lock. The figures include guest execution, QEMU and screen polling. `sources/atlas-readback.txt` identifies the installed image. The final test guests exited. No screenshot viewer was launched.

## Step 6: Publish the technical report and verify the remote artifacts

I wrote the report after the replay and recovery checks, following one client through registration, ordering, input, resize and removal. I used the clipped click as a calculation the reader can repeat. The chapter separates measured times, explicit buffer sizes and service-level accounting.

The vault copy has six unedited guest captures beside it. All sixteen remain in the ticket. I verified the published vault commit against the remote main branch.

### Prompt Context

See Step 3 for the original publication request.

**Assistant interpretation** — Deliver a textbook-style account and keep its source evidence accessible after the working directory changes.

**Inferred user intent** — Allow a developer to reproduce the experiment and reason about its limitations without the original terminal history.

**Commit (code)** — Research evidence `26712de`, Genode `9cc350f6f4`, go-go-parc `af8c28fd734cb295ca9575f7c0b9634ccb2197ed`.

### What I did

- Added the second design document and copied its chapter into `Research/2026/12/18/ARTICLE - Atlas in Sculpt - Window management with Blink and independent Genode views.md`. Updated the repository launcher table and ticket index. Ran docmgr doctor for GENODE-016 and GENODE-019.

### Why

- The original design describes intended behavior. The report identifies exactly what shipped in the prepared image and what was exercised.

### What worked

- Verified 22 source and evidence targets using Git object lookup, compared each vault figure against its ticket counterpart byte for byte and checked the installed image hash. Pushed the evidence and vault, then verified the source branch and vault heads with `git ls-remote`.

### What didn't work

- The four startup observations are insufficient to attribute a per-component cost. Web and Folio still have fixed dimensions. A replacement shell reconstructs default placement rather than persisting the previous stack.

### What I learned

- The strongest evidence combines the known unclipped origin, independent client coordinates and the image. Hash equality checks browser content independently of desktop styling.

### What was tricky to build

- The two Markdown locations require different image paths. The copies share a chapter and use local relative image links. The code and data links use immutable revisions.

### What warrants a second pair of eyes

- Review whether readiness and host capture sampling are adequate for GENODE-017. The detailed report distinguishes the first detected change from a stable screenshot.

### What should be done in the future

- Integrate the profile with the clean GENODE-016 build, then measure the desktop with comparable backing media and component-level CPU and RAM accounting. No new guest is needed to read the captured evidence.

### Code review instructions

- Start with the table of source links in Chapter 8. Follow the action from `ui/main.tsx` into `Desktop::present`, then compare `decorator_gui.h` with `sources/full.serial`. Compare frames 12 and 13 in the bounded case with the second `DESK shell ready` in the replacement run.

### Technical details

- The lab shortcut is `~/code/others/sculpt-lab/try-atlas`. Headless tests used two vCPUs and 8192 MiB. All Atlas test VMs exited. The independent clean build continued in tmux. The publication commit contains only the article and its six figures.
