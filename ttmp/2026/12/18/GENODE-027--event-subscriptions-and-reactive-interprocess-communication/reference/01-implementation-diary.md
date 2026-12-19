---
Title: Implementation diary
Ticket: GENODE-027
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Delivering revision changes to Blink and HTTP subscribers"
LastUpdated: 2026-12-18T19:20:48.19884712-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Set the acceptance test before changing the runtime

A view needs to learn when another writer changes a task. The previous Notebook implementation asked the database about the current search once per second in every open editor. GENODE-025 measured six background commands during three seconds with two idle editors. A better contract for this workload is to deliver a change notification after a successful command and let a view request the latest state.

### Prompt Context

See [the request for the series](../../GENODE-026--javascript-service-sdk-and-application-packaging/reference/01-implementation-diary.md#step-1-set-the-acceptance-test-before-changing-the-runtime).

**Assistant interpretation** — Delivering revision changes to Blink and HTTP subscribers

**Inferred user intent** — Replace data polling with independent watches and verify idle traffic and two-way edits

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

- A held request occupies its entire connection.

### What was tricky to build

- The prototype must preserve the component boundaries already measured. Keep native capabilities in their owning processes.

### What warrants a second pair of eyes

- Check the limitations and failure observations against real guest behavior in the next step.

### What should be done in the future

- Replace data polling with independent watches and verify idle traffic and two-way edits

### Code review instructions

- Read the implementation guide and compare its pseudocode to the file references, then use the qualification sequence before closing the ticket.

### Technical details

- Target a base-hw QEMU guest with two CPUs and 8 GiB. Standalone V8 and the Blink archive are existing source builds. This is independent of the clean Chromium rebuild.

## Delivery

The reMarkable cloud accepted the guide in /ai/2026/12/18/GENODE-027. The upload returned OK.

## Step 2: Replacing periodic reads with Genode signals and browser events

Replaced idle reads with a separate watch on each native subscriber and one browser event stream per tab. Both idle samples recorded zero snapshot reads.

### Prompt Context

See the [original request](../../GENODE-026--javascript-service-sdk-and-application-packaging/reference/01-implementation-diary.md#step-1-set-the-acceptance-test-before-changing-the-runtime).

**Assistant interpretation** — Delivering revision changes to Blink and HTTP subscribers

**Inferred user intent** — Replace data polling with independent watches and verify idle traffic and two-way edits

**Commit (code)** — Public Sculpt Lab 2481663f5268b280db03955aabfb3080215c8d3a

### What I did

- Implemented cf5b401. Ran 01-image.sh events27, 02-boot.sh events27 sub27 sub27 and 02-events.mjs sub27 with the native surface visible.

### Why

- A suspended watch on the sole request session would prevent the editor from submitting its own write. Reuse the Report session abstraction twice.

### What worked

- Two browser tabs saw the first change in 125 ms. Both observed a PS/2 toggle, converged on generation five after a disconnect and burst, and stayed at 22 reads in the final idle interval.

### What didn't work

- The intentional empty task generated Studio request: invalid task with no generation advance. The serial log also showed two native renders of generation 2. A command result and its notification can both cause a render.

### What I learned

- Three initial views now need no periodic application reads, though the native HTTP timer still checks sockets.

### What was tricky to build

- Registration compares the last seen generation on the entrypoint. Keeping the pending flag on the live session eliminates abandoned watchers.

### What warrants a second pair of eyes

- Two event streams are the measured deployment. The extra sessions reserve two Report buffers and heavy writes can still cause redundant reads.

### What should be done in the future

- Use instance identity in addition to generation for lifecycle transitions.

### Code review instructions

- Follow Root::watch and Root::changed through Channel::Watch into blink_state and the gateway. Read the event test beside sources/traffic.txt.

### Technical details

- The base-hw image reuses source-built V8 and Blink with new native clients. The separate clean Chromium compile stopped on comparison and namespace diagnostics in the password manager translation units.

## Step 3: Publish the milestone

Committed the full article in go-go-parc as 146ff06 and pushed main. The public implementation is 2481663f5268b280db03955aabfb3080215c8d3a. The implementation report and evidence remain in this ticket.
