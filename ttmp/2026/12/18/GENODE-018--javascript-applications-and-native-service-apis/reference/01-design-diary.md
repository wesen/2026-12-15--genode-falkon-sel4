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
