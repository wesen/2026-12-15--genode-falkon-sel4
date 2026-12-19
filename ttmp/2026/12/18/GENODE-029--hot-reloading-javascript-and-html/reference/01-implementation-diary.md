---
Title: Implementation diary
Ticket: GENODE-029
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Updating service code and user interfaces without rebuilding the guest"
LastUpdated: 2026-12-18T19:21:07.850379609-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Set the acceptance test before changing the runtime

A developer should be able to change the code of a running application, see the new behavior in both views and keep the data already committed. The central problem is agreeing on which version owns a command while the replacement is in progress. Replacing an HTML string alone cannot update the service closure in another process.

### Prompt Context

See [the request for the series](../../GENODE-026--javascript-service-sdk-and-application-packaging/reference/01-implementation-diary.md#step-1-set-the-acceptance-test-before-changing-the-runtime).

**Assistant interpretation** — Updating service code and user interfaces without rebuilding the guest

**Inferred user intent** — Update a running service and document in both clients and prove data retention and rejection of invalid builds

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

- The existing page exceeds a Report buffer. Only application modules should change.

### What was tricky to build

- The prototype must preserve the component boundaries already measured. Keep native capabilities in their owning processes.

### What warrants a second pair of eyes

- Check the limitations and failure observations against real guest behavior in the next step.

### What should be done in the future

- Update a running service and document in both clients and prove data retention and rejection of invalid builds

### Code review instructions

- Read the implementation guide and compare its pseudocode to the file references, then use the qualification sequence before closing the ticket.

### Technical details

- Target a base-hw QEMU guest with two CPUs and 8 GiB. Standalone V8 and the Blink archive are existing source builds. This is independent of the clean Chromium rebuild.

## Delivery

The reMarkable cloud accepted the guide in /ai/2026/12/18/GENODE-029. The upload returned OK.

## Step 2: Replacing a live V8 service and its Blink view on Genode

Replaced service logic, TSX, HTML and CSS with the VM running. The qualification rerun exposed a lost click, which I reproduced with a held read, fixed and retested.

### Prompt Context

See the [original request](../../GENODE-026--javascript-service-sdk-and-application-packaging/reference/01-implementation-diary.md#step-1-set-the-acceptance-test-before-changing-the-runtime).

**Assistant interpretation** — Updating service code and user interfaces without rebuilding the guest

**Inferred user intent** — Update a running service and document in both clients and prove data retention and rejection of invalid builds

**Commit (code)** — Public Sculpt Lab 4d3fca78b4d5f7b7fc95f8bdfaf8be41d6fffafc

### What I did

- Committed the reload path and Tally copy changes in 80e3507, then the client command fix in 6239282. Built the Studio document with pnpm run check and the package compiler. Used GENODE-028/scripts/03-refresh.sh catalog fixed29, booted proof29 and ran 04-lifecycle.mjs proof29 install, 02-identity.sh proof29 fixed29, 01-reload.mjs proof29 and a second identity capture. Compared both files with cmp.

### Why

- The package contains a service factory and document resources. Both must change while the guest, document and durable database continue. Keeping the shared transport makes that test measurable.

### What worked

- The compiler, schema and snapshot errors all left the measured original snapshot in place. Valid version 2 changed generation 9 to 10 and instance 5 to 6. The first button press changed the total from 3 to 8. Both screenshots show the new heading and color. The supervisor and Blink each started once.

### What didn't work

- The first run passed in 646 ms. Screenshot review caught “1 entries”. I fixed singular and plural text and repeated the run on round29. The replay then timed out at “1 entry this session” with generation 3 and no action. Holding the refresh in 03-overlap.mjs reproduced the missing command with 1 !== 2. The problem was the early return in exchange during reads. I added one pending command and repeated qualification on a new overlay.

### What I learned

- An event refresh and a mutation can compete even when only one user is clicking. The instance must be retained from the original event, including across a deferred send.

### What was tricky to build

- Test the ordering by intercepting exactly one read, waiting until the release function exists, clicking and then releasing. The second test on version 2 produced 8, 13 and 18. It did not need a timing sleep.

### What warrants a second pair of eyes

- Review trusted preflight assumptions, shared V8 authority, and the ordering of activate and publish. A candidate view that fails at render time is outside this test. The ordinary deploy command bundles TypeScript and does not typecheck arbitrary external directories.

### What should be done in the future

- Keep schema migration, independent process isolation and transfer of unsaved drafts separate from code replacement.

### Code review instructions

- Compare scripts/01-reload.mjs, 02-identity.sh and 03-overlap.mjs with sources/evidence.txt. Inspect the catalog UPDATE and the pending command in client.tsx. The README includes the operator commands. A separate GENODE-016 speech build flag correction was mirrored in 886c159 while this experiment ran.

### Technical details

- On the final run, QEMU PID 1547122 and the backing image plus five ELF hashes matched. Host time to verified replacement was 1,156 ms. Booted studio-demo with the proof29 overlay and confirmed recovery before the overlap test. Left that guest on 127.0.0.1 port 8081 and the independent Notebook on 8080.

## Step 3: Publish the milestone

Committed the full article in go-go-parc as 7174881 and pushed main. The public implementation is 4d3fca78b4d5f7b7fc95f8bdfaf8be41d6fffafc. The implementation report and evidence remain in this ticket.
