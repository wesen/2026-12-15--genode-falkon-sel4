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
