---
Title: Implementation diary
Ticket: GENODE-037
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Fleet application lifecycle and supervision"
LastUpdated: 2026-12-18T21:33:23.309790225-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Establish the boundary and deliver the guide

I traced a package through initial installation, typed grants and dispatch. I also read the sandbox implementation that emits a child exit value. The guide separates a deliberate stop from an observed exit.

I stored the guide in the ticket before implementation and delivered it to the reMarkable cloud.

### Prompt Context

**User prompts (verbatim)**

> ok, create the tickets 036-041 and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable. (for each ticket).
>
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

> after each ticket, wr write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement and qualify Fleet application lifecycle and supervision as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — Baseline cf19161 in the Genode checkout.

### What I did

- Created the ticket, guide, diary and tasks with docmgr. Reviewed the GENODE-035 data and code paths before writing.

### Why

- A manifest can describe a service before its provider is ready. Starting all applications in parallel cannot establish that the first snapshot will succeed.

### What worked

- The local Node probe returned the JSON application order from an SQLite upsert, and a compiled service factory returned Hello. The cloud returned OK: uploaded for GENODE-037 under /ai/2026/12/18/GENODE-037.

### What didn't work

- The first tmux heredoc for the ticket batch created an empty log and no workspace. I created 036 with docmgr directly and placed the other commands in its scripts/00-tickets.sh. The batch then created all six workspaces.

### What I learned

- The child report supplies a version, ID and optional exited value. A restart must match the current epoch.

### What was tricky to build

- Keeping the admin path independent from worker replies is necessary during startup and live change.

### What warrants a second pair of eyes

- Review trusted labels and the matching behavior under asynchronous startup. The old five-view allocation must also be checked with a sixth view.

### What should be done in the future

- Run an integrated base-hw guest after the six guide uploads and check real process reports.

### Code review instructions

- Read design-doc/01 and its file references, then compare the event paths with the preceding ticket’s replay.

### Technical details

- The baseline used two virtual CPUs and 12 GiB with existing source-built V8 and Blink components. No new guest result claimed yet.

## Step 2: Make lifecycle decisions in the manager

The installed package, live epoch and proposed replacement have different lifetimes. I kept the three maps and added planning over declared imports, review for first installs, an uninstall guard, and an exit handler keyed by child name and epoch.

### Prompt Context

See Step 1 for the original user messages.

**Assistant interpretation** — Implement and qualify Fleet application lifecycle and supervision as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — 8ab72cc, 0536a04

### What I did

- Forwarded matching nested init reports, added a controlled worker exit and extended the Studio operator commands.

### Why

- An old exit report must not restart a new worker that happens to have the same name.

### What worked

- The service rebuild finished in tmux services36. The combined manager and worker scripts parsed during staging.

### What didn't work

- Sequential host starts in the previous demo did not establish any dependency behavior. The integrated test now asks to start Web first.

### What I learned

- Dependency readiness arrives on the worker receive path. A lifecycle wait cannot hold that path or prevent an operator stop.

### What was tricky to build

- Graph admission must account for the complete missing set before publishing a provider. The planner walks imports before consumers.

### What warrants a second pair of eyes

- Review the shape of actual init exit records and compare it with the handler before accepting the recovery claim.

### What should be done in the future

- Verify exit and dependency removal with the operator socket and capture the launcher review.

### Code review instructions

- Follow plan, launch, receive, supervise and lifecycle in manager.js. Compare shell and worker authorization in handle.

### Technical details

- Six views at 704 MiB plus nine 64 MiB workers fit the 5 GiB allocation. The capability envelope is 6 × 2048 + 9 × 1024 + 1024 = 22528. The outer shell gives up the additional 2048.

## Step 3: Start Web from an empty graph and observe two real exits

I installed seven system packages and staged Monitor through the trusted socket. The first application start named only Web. Each missing provider reached receive before the next dependent began. The first controlled worker exit caused a replacement, the next removed the failed pair. I then attempted to uninstall the stopped worker and asked Fleet to start the installed Web application again.

The second run repeated the failure sequence with the revised manager. I added a host fixture to cover graph failures that should never require starting a guest.

### Prompt Context

See Step 1 for the original user messages.

**Assistant interpretation** — Implement and qualify Fleet application lifecycle and supervision as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — 0536a04, c78bd53, research 7fd3952

### What I did

- Captured the startup and two exit sequences in sources/guest.txt. Ran scripts/01-manager.mjs against the actual policy and manager. Exercised the package review through Atlas rather than approving from the operator.

### Why

- Checking the graph, child report and broker observations separately lets the test distinguish a declaration from an actual ready worker.

### What worked

- Web caused Indexer, Notebook, Pulse and Tasks to start before it reached ready. Tasks went from epoch 4 to 10. The first exit and next ready messages were stamped 165340140 and 165659366 microseconds in the manager clock. The difference is 319.226 ms.

### What didn't work

- Uninstalling stopped Tasks returned “required by web”. This was the desired outcome. Restoring an already running consumer with start web caused Tasks to return at epoch 11. A previously untested same-version restage could also change the proposal a reviewer was looking at, so the revised manager rejects that replacement until decline.

### What I learned

- Package release, worker epoch and native child ID answer distinct questions. Automatic recovery keeps the release and changes the executing pair.

### What was tricky to build

- The two child names can each generate an exit report. The epoch check protects the replacement when an old report arrives. A new manual restart also runs dependency planning.

### What warrants a second pair of eyes

- Check the report parser against nested init output, including the _ui case. The automatic budget is one recovery per explicit start, without a time window.

### What should be done in the future

- Study hung workers and interrupted activations separately. The current supervisor reacts to an explicit exit.

### Code review instructions

- Run the manager fixture, then use GENODE-036 scripts/05-exercise.py with install and exit on a disposable image. GENODE-036 scripts/08-save.sh repeats the exit and dependent-removal test in the integrated sequence.

### Technical details

- The host fixture published no graph for a missing provider, missing method, cycle or over-budget graph. It also checked candidate identity, rejection by a non-Console worker, reserved project IDs and a multibyte source body.
