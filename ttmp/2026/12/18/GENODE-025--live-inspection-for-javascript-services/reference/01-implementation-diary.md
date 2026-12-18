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
