---
Title: Implementation diary
Ticket: GENODE-026
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Building a graphical Genode application without changing native code"
LastUpdated: 2026-12-18T19:20:38.584090017-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Set the acceptance test before changing the runtime

A new task board should require an application package and no changes to a kernel, window manager or native library. The existing Notebook experiment already has a browser UI, an independent application process and SQLite. The difficulty is that its native storage implementation contains the Notes schema and its installer knows the name of the Notes package. This chapter shows where to make the separation permanent.

### Prompt Context

**User prompt (verbatim)**

> ok, create 026-029, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>  for each.
>
> Then implement, and commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> When a ticket is done,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Building a graphical Genode application without changing native code

**Inferred user intent** — Package and run a new task board in native Blink and host Chrome using private SQLite storage

**Commit (code)** — Design checkpoint before implementation

### What I did

- Read the source in the current Genode checkout at d329091. Created the index, tasks, design document and diary with docmgr. Documented the supported trusted-developer experiment.

### Why

- The preceding Notebook image already provides a working application, transport and persistence control. Keep this test distinct and leave that guest running.

### What worked

- Inspected the Report session lifecycle, the HTTP parser, standalone V8 host and SQLite owner. Tested the existing esbuild TypeScript entry point with a default export returning 7.

### What didn't work

- No runtime experiment has been attempted at this checkpoint. The first file lookup for desktop_shell/ui/build.mjs found no file. The desktop package actually invokes ../../workspace/build.mjs.

### What I learned

- The current application embeds its database contract in C++.

### What was tricky to build

- The prototype must preserve the component boundaries already measured. Keep native capabilities in their owning processes.

### What warrants a second pair of eyes

- Check the limitations and failure observations against real guest behavior in the next step.

### What should be done in the future

- Package and run a new task board in native Blink and host Chrome using private SQLite storage

### Code review instructions

- Read the implementation guide and compare its pseudocode to the file references, then use the qualification sequence before closing the ticket.

### Technical details

- Target a base-hw QEMU guest with two CPUs and 8 GiB. Standalone V8 and the Blink archive are existing source builds. This is independent of the clean Chromium rebuild.

## Delivery

The reMarkable cloud accepted the guide in /ai/2026/12/18/GENODE-026. The upload returned OK.

## Step 2: Building a task board on the Studio JavaScript SDK

Built a reusable Studio profile, created three tasks from host Chrome, toggled one using QEMU input and read it after a cold boot. Four native hashes matched after staging.

### Prompt Context

See the [original request](../../GENODE-026--javascript-service-sdk-and-application-packaging/reference/01-implementation-diary.md#step-1-set-the-acceptance-test-before-changing-the-runtime).

**Assistant interpretation** — Building a graphical Genode application without changing native code

**Inferred user intent** — Package and run a new task board in native Blink and host Chrome using private SQLite storage

**Commit (code)** — Public Sculpt Lab 180180be05f352563ccb69c29acf02c4b33d5fc2

### What I did

- Committed 1d5fefc. Ran 01-image.sh, 02-boot.sh studio tasks26 tasks26, 03-host.mjs seed, 04-atlas.py tasks26 toggle and 03-host.mjs verify. Rebooted restore26 with the tasks26 disk and verified again.

### Why

- Sharing the existing document libraries keeps the application below the Report size limit. A separate database file removes task SQL from native code.

### What worked

- pnpm run check passed. The package measured 3483 bytes. Native hashes in sources/qualification.txt matched after workspace/studio/stage. The accepted write appeared in both clients and after reboot.

### What didn't work

- 04-atlas.py tasks26 open initially raised FileNotFoundError because the serial log did not exist during image packing. Added the Atlas driver startup guard and reran as test26b. The first guide commit failed git diff --cached --check at diary lines 30 and 32. Removed trailing spaces in the empty quote lines.

### What I learned

- One-second refresh creates six queries in three seconds for two editors. Capture this before changing the client.

### What was tricky to build

- Atlas retains the existing notes child label for placement. The Studio build sets its caption independently of application titles.

### What warrants a second pair of eyes

- The SQL interface is for trusted developer packages. Native process isolation between different dynamic packages is outside this version.

### What should be done in the future

- Carry the measured read count to 027. Keep the Notebook guest on its independent port.

### Code review instructions

- Read workspace/studio/build.mjs, supervisor.js, apps/tasks/service.ts and Database::sdk. Reproduce with the scripts in numerical order.

### Technical details

- The VM uses base-hw, two vCPUs, 8 GiB and existing locally built V8 and Blink archives. The separate browser build required the Autofill patches aab0a2f and d087dc5. Its first context-bearing diff failed whitespace checks, so the tracked copies use context-free hunks verified against the pinned files.

## Step 3: Publish the milestone

Committed the full article in go-go-parc as 8100015 and pushed main. The public implementation is 180180be05f352563ccb69c29acf02c4b33d5fc2. The implementation report and evidence remain in this ticket.
