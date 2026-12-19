---
Title: Implementation diary
Ticket: GENODE-025
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Tracing a save from HTTP to SQLite and back"
LastUpdated: 2026-12-18T18:34:59.62456199-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Define the experiment and the evidence

A saved document in the browser tells you that the path worked. It does not identify how long a storage operation took or whether a client is sending repeated refresh requests. This milestone makes the active components visible during the operation. Reuse the Atlas component graph for resource accounting and add application events where native code knows the command, result and request boundaries.

### Prompt Context

See [GENODE-021, step 1](../../GENODE-021--asynchronous-genode-services-for-standalone-v8/reference/01-implementation-diary.md#step-1-define-the-experiment-and-the-evidence).

**Assistant interpretation** — Tracing a save from HTTP to SQLite and back

**Inferred user intent** — Extend the independently replaceable Notes components with tested, observable native services.

**Commit (code)** — Planning checkpoint before implementation.

### What I did

- Reviewed `repos/gems/src/app/sculpt_manager/main.cc`. Reviewed `repos/gems/experiments/desktop_shell/src/app/desktop_shell/main.cc`.

### Why

- Serial scraping alone loses semantic context. A second component graph would repeat working code.

### What worked

- Atlas already publishes PD counters via _report_components.

### What didn't work

- Existing graph data does not identify application requests.

### What I learned

- A durable event database would write to the same storage being measured. Keep this inspector ephemeral and measure the effect of refresh traffic.

### What was tricky to build

- A global timeline requires explicit clock calibration. Measure complete operations on a single clock and preserve causal order using identifiers.

### What warrants a second pair of eyes

- Use a unique synthetic string and verify it is absent from the inspection response and event log. Exercise history wrap and a service restart.

### What should be done in the future

- Compare idle and active refresh traffic. Capture the live dashboard and the Atlas resource view. State any missing stages or counters explicitly.

### Code review instructions

- Measure a successful create and save, a stale edit and a search. Confirm operation counts, ordering and units. Check that inspection itself does not flood the history.

### Technical details

- One developer, the three service components and the local and remote editors of 024. Present recent operation names, outcomes, request correlation, counts and measured durations where available. Show RAM and capability usage from Sculpt as separate sampled values. All observations must remain bounded and must omit note contents, search terms and raw HTTP messages.

## Step 2: Measuring a Notebook save across V8 and SQLite

A bounded activity table now correlates queue, V8 application, SQLite and server intervals. Atlas samples independently showed the application and storage component resources.

### Prompt Context

See the [original request](../../GENODE-021--asynchronous-genode-services-for-standalone-v8/reference/01-implementation-diary.md#step-1-define-the-experiment-and-the-evidence).

**Assistant interpretation** — Tracing a save from HTTP to SQLite and back

**Inferred user intent** — Display live service events and resource samples without document contents

**Commit (code)** — Public Sculpt Lab 0d17a8eb40776c253f83ef1b46f41d690a227ff3

### What I did

- Implemented d329091. Built the instrumented components with 01-build.sh notebook stage. Ran 01-image.sh lab25a staged and booted guest25a with a private overlay. Ran 02-trace.py, 03-activity.mjs and 04-atlas.py, then booted restore25 and reran 02-trace.py reset plus the full HTTP probe.

### Why

- The command queue knows the operation and request ID. SQLite knows its local elapsed time. The HTTP host knows when the Promise resumes. Joining these durations by identifier keeps each clock local.

### What worked

- Verified history wrap, stable completion order, accepted and stale writes, lookup, unknown command classification and the absence of a random marker in the serial log and inspector. Restored three documents with integrity ok. Verified four screenshots and a live host page.

### What didn't work

- The first measurement script labeled both runs as if the guest editor was open. The second run had switched to Activity. Corrected the labels in the retained transcript and added the inspecting script argument. The raw counts are unchanged.

### What I learned

- Six application calls per three seconds fell to zero when both views switched to inspecting. Seven reported inspections include the final measurement call. Sample 22 spent 13.124 of 13.436 ms in database.run.

### What was tricky to build

- Intervals are inclusive. The gateway joins its measurements only in the web view. A missing sample must stay distinct from a measured zero.

### What warrants a second pair of eyes

- Counters are per process. A single workload and a concurrently compiling host limit conclusions about performance. The diagnostic API is localhost research code.

### What should be done in the future

- Study notification-driven refresh and repeat timing distributions on a quiet host. The full clean Chromium rebuild remains separate.

### Code review instructions

- Check sources/timing.txt against the arithmetic and screenshots. Inspect JS command admission and the fields copied into history. Confirm the SQL timer starts after dispatch.

### Technical details

- At user request I started a fresh notebook-demo tmux guest from lab25a with a distinct demo.qcow2. Verified the host listener on 127.0.0.1:8080, health JSON, two generated documents and a 331925-byte root response. Left this guest running for manual tests.

## Step 3: Publish the milestone

Committed the full article in go-go-parc as 8853a6f and pushed main. The public implementation is 0d17a8eb40776c253f83ef1b46f41d690a227ff3. The implementation report and evidence remain in this ticket.
