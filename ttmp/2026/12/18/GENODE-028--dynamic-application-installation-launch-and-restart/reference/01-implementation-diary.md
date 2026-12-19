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

## Step 2: Installing a second JavaScript application in a running Sculpt guest

Installed Tally after Tasks had already saved data, then compared a JavaScript restart and a cold QEMU boot against the same overlay.

### Prompt Context

See the [original request](../../GENODE-026--javascript-service-sdk-and-application-packaging/reference/01-implementation-diary.md#step-1-set-the-acceptance-test-before-changing-the-runtime).

**Assistant interpretation** — Managing a persistent application catalog inside a running guest

**Inferred user intent** — Install a second application after boot and verify launch restart isolation and recovery

**Commit (code)** — Public Sculpt Lab 5734e96fd8becc5c42fa442032da96cfd54314aa

### What I did

- Built the x86 pc_uart package with 01-uart.sh, routed COM2 to the application and committed the catalog, selector, CLI, Tally and image audit as 31c8f9a. Ran the image check and 03-refresh.sh catalog install28. Booted life28, ran 04-lifecycle.mjs life28 install, saved the Atlas screen, quit, then booted cold28 with the life28 overlay and ran recover.

### Why

- An install needs to deliver previously absent code. Keeping this operation on a private Terminal session preserves the existing browser API and lets both clients use one selection.

### What worked

- The driver opened IRQ 3 and a 2,528 byte operator command produced a visible choice in 496 ms. Three observations survived restart and cold boot. Browser installation and an action on the obsolete instance were rejected. The original Tasks row survived both switches.

### What didn't work

- The driver archive builder did not traverse a symlink. I staged the actual driver sources. The image audit then reported “cmp: depot/lab/raw/studio_serial/local/*: No such file or directory”. I compared the driver ELF directly and reran readback. Removed trailing spaces from two console lines before publication. GitHub returned an internal error on the first push. The retry and remote SHA check succeeded.

### What I learned

- Catalog identity, service lifetime and view generation change at different times. Startup selects Tasks while retaining the installed Tally package.

### What was tricky to build

- The carrier is a stream, so a callback can contain a partial command. Agent::Operator retains incomplete frames and discards overflow through the next delimiter.

### What warrants a second pair of eyes

- Review the Terminal route, the trusted-module assumption and the order of instance checks inside serialize. The restart is a fresh factory invocation in the original isolate.

### What should be done in the future

- Add separate children if independent resource limits become a requirement. Current acceptance covers cooperative packages only.

### Code review instructions

- Start with scripts/04-lifecycle.mjs and sources/evidence.txt. Compare the stored counter in apps/tally/schema.sql with the closure in service.ts. Follow manage, install, launch and restore in supervisor.js.

### Technical details

- base-hw, two vCPUs, 8 GiB, QEMU local port 8081, separate overlay. Generation 9 and instance 5 at the end of the first run. The new supervisor reached generation 1 and instance 2. The independent GENODE-016 build also received two mirrored source corrections in f766043.

## Step 3: Publish the milestone

Committed the full article in go-go-parc as 29b176d and pushed main. The public implementation is 5734e96fd8becc5c42fa442032da96cfd54314aa. The implementation report and evidence remain in this ticket.
