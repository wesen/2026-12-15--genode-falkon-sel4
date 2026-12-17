---
Title: Implementation diary
Ticket: GENODE-008
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/workspace/services.ts
      Note: Typed Report and ROM operations
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/workspace/test.mjs
      Note: Host review using the actual role programs
ExternalSources: []
Summary: Investigation, implementation and validation history.
LastUpdated: 2026-12-17T13:55:32.232910684-05:00
WhatFor: Implement the collection, live console, notifications and process display
WhenToUse: When investigating a change or repeating an experiment.
---

# Implementation diary

Follow the [project request and initial evidence](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content) and [milestone design](../design-doc/01-designing-the-desktop-and-its-applications.md). The ticket records implementation outcomes separately from the proposed design.

## Step 1: Build and test the document that will replace the fixture editor

The store now has a single editor which can be replaced without changing its protocol. I wrote a local desktop called Folio with a saved-page library, a JavaScript console and a view of the actual process reports. This step records the controlled host preview. A visual pass in the host browser alone cannot qualify the Genode application.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**User prompt** — “also, make shit look gooood.” Follow-up “clean elegant functional design”.

**Assistant interpretation** — Use a legible, restrained UI at the existing 1024 by 768 guest resolution, with functional keyboard and pointer paths.

**Inferred user intent** — Give each independent service a visible purpose. Preserve unfinished work when switching views, and keep local code separate from browser inputs.

**Commit (code)** — `8ca30138f4c9c2b9531d03a18110317c7d9d3be9` — Build Folio with a saved-page library, native V8 console and process view.

### What I did

- Created `repos/gems/experiments/workspace` with a pnpm lockfile, React, TypeScript, React Redux, Redux Toolkit and RTK Query mutations. Probed the package set with a server render and a minimal esbuild document. Tested a React root in headless Chrome with three Lucide icons, a mutation resolving to `ok`, `crypto.getRandomValues` and a service fixture returning the initial JSON snapshot. Drew an original logo and landscape in inline SVG, selected Lato and used a restrained dark green accent. The application, icons and style are compiled into one self-contained UTF-8 document.

### Why

- Blink's empty local document has no network fetch path. Inlining the application removes any dependence on web resources or a host web server. The console transport publishes a source string through the dedicated session and never evaluates it in the document. The UI submits a bounded edit only after receiving a matching proposal for an existing item.

### What worked

- `pnpm run build` produced a 351,106-byte document. `pnpm test <ticket>/sources/screenshots` ran the three actual role programs for the store, console and notices in independent host-side V8 contexts. Eight mutations and four expressions passed. The test checks escaped text, a Unicode note, a removed query and fragment, duplicate URLs, oversized UTF-8, search, removal, service absence, retained drafts and a local console edit. It prevents network requests and tests layout overflow. The preview browser was Chrome 138.0.7204.168.

### What didn't work

- The first test looked for a revision inside a text run containing other words. I isolated the revision value in its own span. A second test found both the background and modal note inputs. I scoped it to the dialog. The layout test then found six extra pixels from a negative margin on the remove button. I removed it. Finally, the console result matched a hidden library title. The test now checks the transcript itself. `wstest05` passed.

### What I learned

- Keeping all three views mounted preserves drafts and the console transcript. Test selectors have to specify which visible surface owns a result. In the browser preview there is no privileged path from inline note content to execution.

### What was tricky to build

- Report and ROM supply the most recent value. One request can be outstanding per channel. `generation` and `seq` come from the document. A console response is matched before reconstructing the proposed edit. UTF-8 size is checked before calling native code.

### What warrants a second pair of eyes

- Review `services.ts` generation, request locking and publication ordering. Look at the case where a console can update the same note while the editor has a draft. Review `test.mjs` to see that process rows are controlled fixtures from the service experiment. The browser and monitor shown in the final guest must be real.

### What should be done in the future

- Run the same document in a Genode window, check React's event scheduling, inspect the native captures, and exercise replacement and cold startup. Add full browser integration only after those checks.

### Code review instructions

- Open [the host library](../sources/screenshots/host-library.png), [the local console test](../sources/screenshots/host-console.png) and [the controlled system view](../sources/screenshots/host-system.png). Compare the last one with the live guest observations that follow. Rebuild with `pnpm install --frozen-lockfile && pnpm run build && pnpm test`.

### Technical details

- Probe and test logs remain under `sources` and the matching tmux scripts under `sources/local`. The live bridge uses two Reports and four named ROM sessions. The wire limit is 4,096 bytes including the final zero. The editor uses a fresh 16-byte random generation rendered as 32 hexadecimal characters. The filter displays the most recently saved item first, while the console sees the original store order.

## Step 2: Boot the native desktop and trace two independent input defects

I assembled a standalone Sculpt image containing the local document, four V8 processes, their Report server and the recall file system. The first guest parsed the document and showed all six participants. I could click the process list, but keyboard text never reached the application.

Two separate defects appeared. The GUI route picked the wrong label for a deployment without the window manager. Later, entering Console inserted a literal 2 in its newly focused input. I reproduced both with real PS/2 input, corrected the route and consumed the shortcut in the document.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Bring the complete interface into a real Genode GUI session and review its behavior under keyboard and pointer input.

**Inferred user intent** — Use a clean interface with real actions and authoritative feedback, including a command console that can read the collection.

**Commit (code)** — `5b50644912787729deb1019e1869683f924ef17b` deploys Folio. `44c40874c50bac323a71cbea8d131d0021b1ba23` consumes the navigation key.

### What I did

- Added a workspace profile, stage and build tools, the `panel` GUI connection and six data routes. Packaged the three weights of Lato and their copyright notice. Factored common disk construction into `tool/pack-sculpt-image`, and extended `tool/check-sculpt-image` to verify unpacked content and actual ELF dependencies. Wrote a keyboard replay using the existing monitor.

### Why

- The previous fixture had validated the protocol without exercising HTML form submission, native focus, asynchronous rendering or input targeting. The service-only profile also had no graphical client.

### What worked

- The second boot accepted N for the [new page dialog](../sources/screenshots/focus-add.png). I saved three separate addresses, read their titles through the real console service and used the next two expressions to retain an address and edit its note. A fourth expression read the new value. All three consumers saw revision 4. The control disk eventually held five committed changes in 477 bytes.

### What didn't work

- The [first screen](../sources/screenshots/initial-no-focus.png) was dimmed and showed an unexpected session label. `option/sculpt` configures `gui_focus` to select the literal `focus` when the manager is hidden. Giving the local client the label `panel` did not satisfy that rule. A separate [shortcut leak](../sources/screenshots/focus-console-start.png) inserted a 2 after switching views. The control used Backspace to remove it.

### What I learned

- A mouse target and a keyboard focus owner are different. I followed `option/direct_system_shell` and mapped the route to `focus`. Then I added `preventDefault()` for view changes so the keydown cannot send its character to the input it just focused. The new host regression checked an empty field on entry and a subsequent literal 3 inside the editor.

### What was tricky to build

- The standalone mode delegates the single visible surface directly to Nitpicker. Independent browser and panel sessions still need a window manager for layout and focus. The disk builder must also distinguish the permanent repository build from a locally relinked diagnostic, which has no binary archive hash.

### What warrants a second pair of eyes

- Review the six host routes and the service-only network boundary. The initial visual check used the older-object Blink link with the aligned allocator. It qualifies this deployment path while the independent Chromium build proceeds.

### What should be done in the future

- Repeat a complete edit, replacement and cold start with the new shortcut. Verify host and guest separately. Keep driver and libc warnings visible alongside the successes.

### Code review instructions

- Inspect `repos/gems/sculpt/option/folio`, `repos/gems/sculpt/gui/default` and `repos/gems/experiments/workspace/{main.tsx,test.mjs}`. Review [the trace](../sources/initial-trace.txt) against the actual screenshots and the first stage of [01-replay.py](../scripts/01-replay.py).

### Technical details

- The input document hash changed from `35d31b174a2bebdb4d6bac4d10060c1fffc2641af1535f10cbdf2225945d8819` to `f1abff3cc229311975147f577770cbefa94ad31f1cb47811af5aa3eb89248410` after canceling the shortcut. The host replay in Chrome 138.0.7204.168 completed eight store operations and four console evaluations. The image readback scanned 20 ELF files and matched all 22 binary archive files.

## Step 3: Report the actual child start and recover a draft through a store replacement

The new store announced that it had restored three items and replayed the last request. Folio still disabled Save and displayed an offline banner. These were observations from two sources. The store reported its own work. The monitor read the runtime parent's report. Replacing a second service made the store appear healthy and moved the incomplete marker to the other process.

I changed the point at which Genode reports a started child. I repeated the full interaction twice, stopped the second guest, compared each saved field with the original fixture and started a third guest against the closed overlay. That guest restored all three notes and evaluated one expression without committing a write.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Verify a substantial HTML application, including what the user can keep doing while a service is replaced.

**Inferred user intent** — Retain the onscreen edit and let the user save it after the replacement becomes available. Check the disk independently of the application UI.

**Commit (code)** — `98beac9cbc377ec15dd0071020ff947dff474e76` in `repos/os/src/lib/sandbox/child.h` and `repos/gems/sculpt/workspace-pc.sculpt`.

### What I did

- Used `scripts/01-replay.py` for the 1024 × 768 guest. Added the Genode, seL4 and V8 pages, evaluated four expressions, edited through the console and typed a second edit in Library. Used the actual Sculpt restart circle for `js_store`. Kept the same editor and waiting draft in memory. Inspected the status panel before and after. Saved the note with Tab, Tab, Enter.
- Compared `ws02`, `ws03`, `ws04` and `ws05` in [the restart matrix](../sources/restart-matrix.txt). In `ws02` the second configuration change was a restart of `js_notices`. I left the other services alone in the remaining runs.
- Checked every item with `scripts/03-readback.py ../folio-verified.qcow2` after QEMU stopped. Reopened the same overlay under `ws05cold`. Ran `items.map(i => i.note)` in the new console.

### Why

- `Sandbox::Child::try_start` checks `_child.active()` at configuration time. Asynchronous environment sessions may finish later. `report_state` still emitted the incomplete state for `RAM_INITIALIZED`. Marking it alive at the actual thread start and requesting an update removes the need for the next configuration change.

### What worked

- The [corrected guest](../sources/native-guest.txt) launched one panel, one console, one monitor, one notification service and two successive store instances. The store restored revision 4, replayed revision 4, then wrote revision 5. The DOM and Redux object checks ran on every collection notification. The [System view](../sources/screenshots/verified-replacement.png) displayed version 1 for the store and 0 for the other five rows.
- The [closed disk](../sources/disk-record.txt) contained 477 bytes with sequence 5, revision 5 and exactly three matching items. The [cold run](../sources/cold-guest.txt) read them and made no changes. The [new console](../sources/screenshots/verified-readback.png) displayed all three notes.

### What didn't work

- Rebuilding `init` alone changed its boot size to 438,944 bytes but left `sandbox.lib.so` at 580,904. The [incorrect status](../sources/screenshots/folio-later.png) persisted. `readelf -d` on `monitor` pointed to the shared library. Building `lib/sandbox` brought that module to 580,928 bytes. A first replay of that image recorded 478 bytes. The first exact-match assertion failed. The [saved field](../sources/screenshots/native-saved.png) showed a final `e` after the period. The editor had retained focus, so the supposedly redundant edit shortcut inserted text. I removed the keystroke and used a fresh overlay. I kept the expected fixture unchanged.

### What I learned

- A component can start successfully while its parent's lifecycle report remains stale. Continued editing and the data returned by another process establish separate properties. The byte-level check detected a mistake that the revision counter could not.

### What was tricky to build

- The script must await real state transitions and let the operator identify the service on the live graph. Its repeatable sequence ends before the destructive gesture. I checked the highlighted service and circle manually before each click. I used the actual focus remaining in the editor on return.

### What warrants a second pair of eyes

- Review the callback at the shared sandbox layer because other Genode users of this library can see the change. Only the pending startup state changes. The monitor still reports an exit, a stalled dependency or missed heartbeats independently. Review the 109 and 152 mapping-cache warnings in the two final runs, the nested signals and a failed munmap lookup in each. No observed failure followed them in the tested operations.

### What should be done in the future

- Retest with the independent GN archive when it completes. The current qualified client still links earlier source-built Chromium objects from the WebEngine build, with no Qt runtime. The integrated desktop must also verify separate browser replacement and a cold reload after an offered page.

### Code review instructions

- Compare [the stale process report](../sources/screenshots/focus-metrics-second.png) with [the corrected version](../sources/screenshots/verified-replacement.png). Check `repos/os/src/lib/sandbox/child.{h,cc}`, `repos/gems/experiments/js_services/src/app/js_service/main.cc` and the deployment build line. The native proof and the cold proof have distinct launch counts and order checks in `scripts/02-check.py`.

### Technical details

- Raw image `a2f40a5b8765e92dcac201f2aba8c54d0a4859d2fae246510afe85d7fdcb5a07`. Both corrected runs use the same raw disk and separate writable overlays. The file digest varies with the randomly generated editor identity. The [disk check](../scripts/03-readback.py) compares the actual item strings, identity presence, sequence and revision. The hardware presented by QEMU used q35, KVM, one vCPU, 8192 MiB and an XRGB display with pitch 4096.

## Step 4: Publish the Folio restart study and original frames

I converted the verified standalone desktop run into [a detailed technical article](../design-doc/02-keeping-an-html-editor-alive-through-a-storage-restart-on-sel4.md). I followed one sentence across two different operations. Restarting the store left the only copy of the draft in the editor. Starting a new machine recovered a value that the replacement store had acknowledged and written to disk.

I published the article with 15 guest frames in the [go-go-parc vault](https://github.com/go-go-golems/go-go-parc/blob/f55aef4fa16ee260d87d9a2fe0dd64b281a0948e/Research/2026/12/17/ARTICLE%20-%20Keeping%20an%20HTML%20editor%20alive%20through%20a%20storage%20restart%20on%20seL4.md). The vault chapter describes the original single-document experiment. The combined browser uses a later version of the host API.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Explain the architecture and the failed runs, then publish a tested chapter for the desktop milestone.

**Inferred user intent** — Give a new engineer enough detail to reproduce the result and diagnose a stale view on their own.

**Commit (code)** — Genode `98beac9cbc377ec15dd0071020ff947dff474e76`, evidence `0caf95740d874824a8b9918d97d6707a0396a579` and vault `f55aef4fa16ee260d87d9a2fe0dd64b281a0948e`.

### What I did

- Recorded the [reference set](../sources/technical-references.md), verified application sources at their original commit and compared the text and every screenshot between the ticket and the vault.

### Why

- A current source link would point to the later two-argument message handler. The original executable used an envelope and one argument. The demonstration needs a stable reference to that version.

### What worked

- Mermaid parsed the process diagram and the request sequence. Every pinned link resolved. The example JSON parsed and all 15 PNGs matched byte for byte. The published file SHA-256 was `9ce763623bc938cb7f89e4a0ff03de744a263f451c2d253244ac67be33236f89`.

### What didn't work

- Another vault author had published a chapter since the prior push. Git rejected my first push. I fetched main, checked that only my article commit was ahead and that the remote did not change this article path, replayed the commit on `bad3544`, pushed and compared the remote head. No unrelated files were staged.

### What I learned

- The process display distinguishes a reported start from a restored document. These observations require different tests. A complete account needs both, plus the disk record for a cold restart.

### What was tricky to build

- The keyboard replay accepts a positional prefix and requires an explicit operator timeout. I checked the invocation against the saved ws05 script and corrected the example before publication.

### What warrants a second pair of eyes

- Review the state change in the sandbox library and the role of `fclose`, `rename` and readback. The test does not verify sudden power loss or simultaneous writers.

### What should be done in the future

- Apply the same separation of runtime, application and disk evidence to GENODE-010. Repeat the application proof with the independently compiled engine after GENODE-006 completes.

### Code review instructions

- Start at the first image of the disabled Save button. Follow the restart matrix, the diagram and the 477-byte observation to the final cold console frame. Run the replay, serial checker and closed-disk reader under scripts.

### Technical details

- The opening and closing images are native guest evidence. The chapter has about 6,500 words, two diagrams, an example command, a six-component memory table and replication instructions. The desktop still uses earlier Chromium objects built from source with the toolkit define.
