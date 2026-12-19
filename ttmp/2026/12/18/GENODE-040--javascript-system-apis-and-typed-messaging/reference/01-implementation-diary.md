---
Title: Implementation diary
Ticket: GENODE-040
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Timers, streams, events, workers and typed network observations"
LastUpdated: 2026-12-18T21:34:20.835624027-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Trace the worker and its timer

I traced the existing headless service, its Report sessions and the native alarm. A second use of the alarm will require scheduling at the shared worker layer. I wrote an implementation guide for the two-process workload and uploaded it before implementation.

### Prompt Context

**User prompts (verbatim)**

> ok, create the tickets 036-041 and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable. (for each ticket).
>
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

> after each ticket, wr write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement the GENODE-040 JavaScript system interfaces as one observable application path.

**Inferred user intent** — Give Fleet developers native scheduling and typed interprocess communication primitives for useful JavaScript services.

**Commit (code)** — Baseline `cf19161`.

### What I did

- Read services/include/agent.h, services/js/runtime.js, workspace/studio/fleet/{worker,policy,manager}.js and the Web and Notebook service code. Related the primary sources to the guide.

### Why

- The existing pending operation on the control channel determines what stream protocols the service can support. A reader that requests one row at a time fits that constraint.

### What worked

- The host `node --input-type=module` probe stopped an async generator after three iterations and reported `{ pulls: 3 }`. A Set kept one copy of a duplicate value. The upload returned `OK: uploaded GENODE-040 JavaScript system APIs and typed messaging.pdf -> /ai/2026/12/18/GENODE-040`.

### What didn't work

- No failed product test at this point. The Node probe has no guest timing implications.

### What I learned

- The agent already has the native elapsed clock, one-shot alarm, signal handling and HTTP listener. No native extension is required for these specific operations.

### What was tricky to build

- An application timer can compete with the existing retry of a pending Notebook revision. Both need one scheduler. A staged package must not schedule work before it becomes active.

### What warrants a second pair of eyes

- Review call ordering, identity checks, bounded HTTP responses, scheduler lifetime during activation and broker record checks at both ends.

### What should be done in the future

- Wait for the six guides to be delivered, then qualify the shared runtime and its consumers in one image.

### Code review instructions

- Read design-doc/01 and follow the file table. Inspect the counter in the generator probe before the asynchronous service tests.

### Technical details

- The planned service adds a 64 MiB worker and 1,024 assigned capabilities. The guest test reuses port 8082 and requires Pulse before Web on a fresh catalog.

## Step 2: Extend the Fleet broker and worker and test two packages

I changed the existing manager type check to accept exact scalar records. I then added one timer scheduler and a pull client to each worker. Pulse and Web are ordinary packaged services that exercise these additions.

The worker and TypeScript declarations are shared with GENODE-039. I isolated that ticket's bindings in two small commits so that storage changes can be reviewed separately.

### Prompt Context

See [the original requests](#step-1-trace-the-worker-and-its-timer).

**Assistant interpretation** — Implement the GENODE-040 JavaScript system interfaces as one observable application path.

**Inferred user intent** — Give Fleet developers native scheduling and typed interprocess communication primitives for useful JavaScript services.

**Commit (code)** — `1dbb897` (broker), `9b9d6ec` (worker and SDK), `6963912` (Pulse and Web). Shared Files and Notebook bindings in `9b7d6ce` and `7392b50`.

### What I did

- Extended the policy check, invocation argument check and result check. Kept the single Report request discipline and changed HTTP handling to queue the whole route operation. Added local synchronous events, one-shot callbacks and a named worker handle.

### Why

- Tenant isolation comes from the existing nested init graph and its routed Report sessions. Pulse only needs the existing program and a configured worker. Web obtains an additional method grant and keeps the NIC. Neither the runtime entry dispatcher nor C++ requires changes for 040.

### What worked

- `pnpm run check` passed from `repos/gems/experiments/workspace`. `node "$tk/scripts/01-host.mjs"` built 1,140-byte Pulse and 1,164-byte Web packages from TypeScript. A controlled clock delivered 61 events, evicting sequence one. Reading three rows fetched exactly three provider results. The shared alarm also retried a simulated unavailable indexer while a second timer waited beyond the 32-bit native limit.

### What didn't work

- The negative examples produced the expected rejections. A numeric cursor encoded as a string failed before dispatch. A provider with a numeric done field failed the result check. An unchanged cursor raised `cursor did not advance` after the first reply. The old GENODE-035 browser fixture supplies Web only an RPC stub. It needs worker and route registration methods to exercise the new package.

### What I learned

- An async generator ran inside `node:vm` using the existing runtime event wrapper. The test injects the clock and Report ports. It uses actual manager receive, dispatch and invoke functions. Host clock measurements are deterministic test inputs.

### What was tricky to build

- A service can register timers while preparing a candidate. A closure checks its owning release against the active release when arming the timer. Activation explicitly arms the new scheduler. A stale signal rechecks deadlines. The fixture checks that the old callback never runs and that a canceled listener stays silent.

### What warrants a second pair of eyes

- Read the timer loop, the same-worker prohibition implicit in waiting for another serialized operation, the precise HTTP routing and the separate service and package manifests. Scheduled callbacks run on the serialized work chain. They cannot wait for another callback on that same chain.

### What should be done in the future

- Exercise the guest and compare provider counters around GET /samples. Pair the output with the init report and the existing application summary.

### Code review instructions

- From the source root run `node "$tk/scripts/01-host.mjs"` and compare with `sources/host.txt`. The script constructs a controlled fixture and writes the temporary bundles to `sources/local/`. Use `git show` on each source commit to review the individual changes.

### Technical details

- The timer split test asks for the first whole millisecond beyond one scheduler wake, a one-second retry and a maximum uint32 delay. The guest test accepts a guest basename and imports the existing deploy.exchange helper without copying the operator transport.
