---
Title: Implementation diary
Ticket: GENODE-028
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Managing a persistent application catalog inside a running guest"
LastUpdated: 2026-12-18T19:20:56.97538262-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Set the acceptance test before changing the runtime

GENODE-026 answers whether different application code can use unchanged native binaries. This milestone asks a separate question. Can a developer deliver another application to a guest that is already running, launch it, restart it, and find it again after reboot? The test needs a package that was absent from the boot image. A menu that selects between two precompiled programs would leave this question open.

### Prompt Context

See [the request for the series](../../GENODE-026--javascript-service-sdk-and-application-packaging/reference/01-implementation-diary.md#step-1-set-the-acceptance-test-before-changing-the-runtime).

**Assistant interpretation** — Managing a persistent application catalog inside a running guest

**Inferred user intent** — Install a second application after boot and verify launch restart isolation and recovery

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

- A host-supplied package needs a channel distinct from the public API.

### What was tricky to build

- The prototype must preserve the component boundaries already measured. Keep native capabilities in their owning processes.

### What warrants a second pair of eyes

- Check the limitations and failure observations against real guest behavior in the next step.

### What should be done in the future

- Install a second application after boot and verify launch restart isolation and recovery

### Code review instructions

- Read the implementation guide and compare its pseudocode to the file references, then use the qualification sequence before closing the ticket.

### Technical details

- Target a base-hw QEMU guest with two CPUs and 8 GiB. Standalone V8 and the Blink archive are existing source builds. This is independent of the clean Chromium rebuild.

## Delivery

The reMarkable cloud accepted the guide in /ai/2026/12/18/GENODE-028. The upload returned OK.
