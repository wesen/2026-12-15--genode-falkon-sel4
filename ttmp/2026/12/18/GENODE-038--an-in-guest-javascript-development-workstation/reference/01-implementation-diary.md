---
Title: Implementation diary
Ticket: GENODE-038
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "An in-guest JavaScript development workstation"
LastUpdated: 2026-12-18T21:33:45.020759295-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Establish the boundary and deliver the guide

I traced the package compiler output to the standalone worker and the local React client. I chose plain JavaScript factory bodies as the source format for the first in-guest environment.

I stored the guide in the ticket before implementation and delivered it to the reMarkable cloud.

### Prompt Context

**User prompts (verbatim)**

> ok, create the tickets 036-041 and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable. (for each ticket).
>
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

> after each ticket, wr write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement and qualify An in-guest JavaScript development workstation as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — Baseline cf19161 in the Genode checkout.

### What I did

- Created the ticket, guide, diary and tasks with docmgr. Reviewed the GENODE-035 data and code paths before writing.

### Why

- The consumer already uses the V8 Function constructor. A direct JavaScript authoring path can exercise real worker deployment without adding a host compiler to the guest.

### What worked

- The local Node probe returned the JSON application order from an SQLite upsert, and a compiled service factory returned Hello. The cloud returned OK: uploaded for GENODE-038 under /ai/2026/12/18/GENODE-038.

### What didn't work

- The first tmux heredoc for the ticket batch created an empty log and no workspace. I created 036 with docmgr directly and placed the other commands in its scripts/00-tickets.sh. The batch then created all six workspaces.

### What I learned

- Compiling a factory for syntax and invoking its code are different trust decisions.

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

## Step 2: Reuse the guest compiler and Studio client

The editor sends service and view source as strings to Console. Fleet builds an ordinary package, assigns its version and rejects replacement of an existing non-editor application. The editor does not need a TypeScript compiler or a host filesystem.

### Prompt Context

See Step 1 for the original user messages.

**Assistant interpretation** — Implement and qualify An in-guest JavaScript development workstation as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — 8ab72cc, f99ac4b

### What I did

- Implemented source editing, reopening, running, restarting and log inspection. A starter counter supplies working service and view bodies.

### Why

- Both runtime contexts already compile JavaScript function bodies. The prototype only needs to move source to the correct context.

### What worked

- Workspace type checking passed. Studio built Console v2 at 6420 package bytes.

### What didn't work

- The initial native pack began before project handling was complete. I added GENODE-036 scripts/04-update.sh to verify a derived disk after replacing the raw scripts.

### What I learned

- Replacing an active package and running a saved but stopped package take different paths.

### What was tricky to build

- Preserving drafts requires a distinct editor key. Only a successful Open increments the revision used to remount the form.

### What warrants a second pair of eyes

- Inspect the fixed no-network and no-database grants, the dev_ namespace and the Console-only operation.

### What should be done in the future

- Use real guest clicks to create and then change a project without a host build.

### Code review instructions

- Read apps/console/service.ts and view.tsx, then follow worker.js project and manager.js project.

### Technical details

- Both new and changed sources use check in fleet/policy.js. Only the destination executes the factory. Syntax checks alone do not prove a valid runtime interface.

## Step 3: Replace both sources through PS/2 input and reopen them after shutdown

I moved the new counter into the left column and left Console visible on the right. In the exploratory run I changed the increment from one to seven and added “plus” to the button text. The two reports retained worker ID 14 and window ID 15. The first malformed input gave a compiler error with no field name, so I labeled the service and view checks independently and repeated the experiment from a fresh disk.

The recorded replay now follows the guide’s one-to-five sequence, starting with invalid service text before any successful run. I published the full technical account with five full-screen captures in the vault.

### Prompt Context

See Step 1 for the original user messages.

**Assistant interpretation** — Implement and qualify An in-guest JavaScript development workstation as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — f99ac4b, c78bd53, research 7fd3952, vault efed0d9

### What I did

- Wrote scripts/01-editor.py for keyboard and mouse replay. It sends no package commands. Wrote scripts/02-processes.py to extract paired child IDs and activation counters from the four boots. Verified the full report body and five assets in each destination.

### Why

- The view label and worker log are independent evidence of the source change. Native child IDs are needed to determine whether a restart occurred.

### What worked

- The final replay observed service.js · Invalid or unexpected token, then release 1 with value 1 and release 2 with value 5. After shutdown the Open action returned both edited bodies and the next click again produced 5.

### What didn't work

- The first replay path used parents[3] and failed with StopIteration before sending any input. I corrected it to parents[2] and reran it in tmux. The first diagnostic did not identify the field until the policy revision.

### What I learned

- Generation changed once for activation and again for the action. The execution epoch remained 9 throughout replacement. A fresh process later started at epoch 5 with release 2.

### What was tricky to build

- The direct execution comparison used a Tasks inspection for the initial child list. I extracted the two named child rows instead of treating the top-level Tasks epoch as the project epoch.

### What warrants a second pair of eyes

- Check that the editor issues only input actions after installation. The host fixture captures graph writes but does not emulate a complete SQLite installation. The guest restart supplies the persistence evidence.

### What should be done in the future

- Test throwing views and power loss between durable catalog update and activation. The present experiment demonstrates compatible successful updates and compilation rejection.

### Code review instructions

- Read the article, inspect sources/processes.txt, compare first-release.png and second-release.png, then check open-project.png and final-desktop.png for the reset closure and recovered source.

### Technical details

- The host fixture reopened a service containing 8192 three-byte characters. The SDK request occupied 25020 bytes. The 65536-byte channel limit applies to serialized envelopes, not a universal source character count.
