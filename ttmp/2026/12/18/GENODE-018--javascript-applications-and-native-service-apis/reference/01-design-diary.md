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

## Step 2: Run a typed, headless V8 writer and recover a saved edit

The test image boots two standalone isolates. The client generates a synthetic note. It verifies the restored body without printing the text.

### Prompt Context

**User prompt (verbatim)**

> ok

**Assistant interpretation** — Proceed with the headless milestone of GENODE-018 while GENODE-016 compiles.

**Inferred user intent** — Prove persistence and lifecycle independently of a renderer.

**Commit (code)** — Genode a972fba

### What I did

- Added workspace/notes/{model,service,probe,fault}.ts, built the entry functions with the existing workspace esbuild and shared protocol.js, factored Storage in js_service, and scoped the notes-test deployment to two Report labels and a private recall volume.

### Why

- A report can outlast its producer. On every start the host generates a 128-bit service ID. A trusted sole writer must answer it with an attachment before saving. The service rejects a retained command. The session route and report_rom single-writer check confer authority.

### What worked

- Ran pnpm run check, node notes/build.mjs, node notes/test.mjs, bash "$ns/02-build.sh" notes-test and bash "$ns/03-boot.sh" notes-test test18b in tmux. Verified 14 ELF files, no Blink executable, V8 12.2.281.28 and NOTES PASS. Recovered revision 0 then 1 after two service exits.

### What didn't work

- The first esbuild read used a path relative to the script. Switched to the workspace root. The image checker scanned the Qt-free files successfully but then required QtWebEngineCore for js_service. Corrected its final executable case, repeated readback and booted.

### What I learned

- Sculpt runtime state reported 33,320,960 bytes and 60 caps for notes_store and 33,189,888 bytes and 58 caps for the probe. Assigned resources are 64 MiB and 1,024 caps each. These are PD figures.

### What was tricky to build

- The JS receiver computes a candidate. The native host replaces and rereads it before sending the acknowledgment. A failure stops the receiver. Only the notes_fault role recognizes the test interruptions.

### What warrants a second pair of eyes

- Inspect the two controlled exits, the restart version guard, and the absence of a GUI, network or eval route on notes_store. A service restart is not a sudden loss of disk power.

### What should be done in the future

- Attach the Blink view after a saved note exists and test unsaved drafts and view replacement.

### Code review instructions

- Follow sources/headless.log in order. Compare the store and probe labels with the matching policies in sculpt/deploy/notes-test.

### Technical details

- Base-hw, KVM, 2 vCPUs, 8192 MiB guest RAM. Disk SHA-256 698a3c37ec6a20a904373e07218bd7e985c344058c823bc560a97c05fe01ae34. The disposable run ended with the monitor quit command.

## Step 3: Attach the local Blink editor, interrupt it and check the pixels

The service published a headless document before the UI process existed. The second deployment consumed a byte-verified copy of that generated record. Two view replacements in the same graphical guest used one continuously running service.

### Prompt Context

**User prompt (verbatim)**

> ok

**Assistant interpretation** — Complete the graphical and lifecycle tasks in GENODE-018.

**Inferred user intent** — Use a shared TypeScript model while keeping the filesystem in a standalone V8 process.

**Commit (code)** — Genode 730aaab

### What I did

- Added a notes role in blink_window, a fixed 800 × 768 Atlas client, a local React and Redux Toolkit editor and an RTK Query mutation for one outstanding command. Kept the view in workspace/notes to reuse the existing pnpm lockfile. Ran scripts/04-relink.sh, 02-build.sh notes, 05-fixture.sh, 03-boot.sh seeded view18b, 06-replay.py view18b initial save reopen close and 10-evidence.sh view18b.

### Why

- A separate headless image establishes the dependency boundary. The normal image includes Atlas, Sketch and Notes. Each profile can route one writer. The original installed Atlas and UEFI images stay separate.

### What worked

- The normal image passed a 25-ELF audit. Ctrl-Q and the Atlas close button recreated view IDs 3 and 4 after ID 2. One service startup and one new save appear in sources/view.log. The saved, restored and titlebar screenshots match across the paper region. The intentional dirty draft has a different checksum.

### What didn't work

- The first screenshot displayed a missing check mark and a stale Saving label. fc-list confirmed DejaVu Sans includes U+2713. Added the font and its copyright to the Notes package. Moved completion into the synchronous state callback. A replay started before the serial log existed. Added the Atlas boot guard to log discovery and reran it.

### What I learned

- The guest writes /recall/notes_store/recall/note.json. The extra recall path component comes from the routed filesystem label. The 202-byte fixture was copied with debugfs from a stopped headless overlay and verified before the first view boot.

### What was tricky to build

- The Playwright test types back to the old body during an outstanding save. Dispatching the acknowledgment must update the authoritative record and leave that draft intact. The host test also checks interrupted saves and a late duplicate.

### What warrants a second pair of eyes

- The writer generation is produced by the trusted local view. The native host generates the service boot challenge. Unlike the initial parent-generation proposal, this relies on the exclusive Report route. scripts/07-check.py rejects a substituted browser label statically. No adversarial guest was run.

### What should be done in the future

- Qualify a real renderer crash, explicit launch on demand and abrupt power loss separately. The demo recreates a closed window automatically.

### Code review instructions

- Run node notes/view-test.mjs under workspace, then scripts/07-check.py against the two captured logs from the Genode root. Compare sources/notes-dirty.png with sources/notes-restored.png. scripts/09-capacity.mjs checks the actual bundled receiver.

### Technical details

- The installed ../try-notes uses notes-hw.img SHA-256 5deada2bd8ac308ccddc58aea911d2b85e4c940ce96fd94815d33a47d848de3e, GTK and disposable writes. QEMU stopped after testing. Source-built standalone V8 and Blink were reused from the prepared development tree, independently of the clean rebuild in GENODE-016. No Qt runtime.

## Step 4: Publish the measured application boundary

The implementation report includes the source map, two deployments, memory observations, tests, diagrams, guest screenshots and reproduction commands.

### Prompt Context

**User prompt (verbatim)**

> After reach milestone,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Publish the results of GENODE-018 in the requested technical writing style.

**Inferred user intent** — Make the experiment reviewable without requiring a build.

**Commit (code)** — Genode 730aaab, ticket evidence 33a0133 and go-go-parc 84021fc

### What I did

- Created design-doc/02-saving-a-note-across-v8-and-blink-process-restarts.md and a full article in go-go-parc under Research/2026/12/18 with four guest captures.

### Why

- The host test and the guest tests establish different properties. The article describes the fixture copy, the service exits and the two in-guest editor replacements separately.

### What worked

- Verified 32 references per copy using local Git blob lookups and image existence checks. Committed only the article and its assets in the vault. Pushed main and verified its tracking status.

### What didn't work

- The graphical demo still emits loader and libc warnings. Recorded them in the report alongside the observed behavior.

### What I learned

- The actual maximum initial ASCII body was 3,787 bytes with the two full-length identifiers. The final commit record was 3,962 bytes including NUL.

### What was tricky to build

- The trace must show a fresh client and one continuing service. A pixel signature alone cannot establish either property.

### What warrants a second pair of eyes

- The test graph uses a generated note and the headless writer is trusted. The static negative configuration test is separate from guest execution.

### What should be done in the future

- A future ticket can replace automatic view recreation with user-controlled launch and termination.

### Code review instructions

- Read the vault article and compare sources/view.log and sources/verification.txt to the saved and restored frames.

### Technical details

- Genode and research repositories both contain the milestone commits. The Chromium clean build continues separately in browser16e.
