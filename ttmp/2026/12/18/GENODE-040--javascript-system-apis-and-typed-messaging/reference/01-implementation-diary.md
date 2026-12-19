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

## Step 3: Prepare a host screenshot and a history measurement

I separated the browser screenshot from the three-call accounting interval. A second HTTP request would itself cause three more provider calls. The history reader also operates after the HTTP counter comparison.

### Prompt Context

See [the original requests](#step-1-trace-the-worker-and-its-timer).

**Assistant interpretation** — Implement the GENODE-040 JavaScript system interfaces as one observable application path.

**Inferred user intent** — Give Fleet developers native scheduling and typed interprocess communication primitives for useful JavaScript services.

**Commit (code)** — `6963912` is still the relevant package revision. Test assets live in the ticket.

### What I did

- Prepared `scripts/03-browser.mjs` and `scripts/04-history.py`. The first reads an actual loopback response in host Chrome and compares the formatted JSON with the original bytes parsed as JSON. The second collects up to 60 rows via the operator, checking adjacent sequence numbers and process epoch.

### Why

- The HTTP endpoint has a deliberate three-row limit. More intervals from the same producer are available without adding an unbounded network route.

### What worked

- A local data URL probe in Chrome rendered a JSON `pre` element. Pressing Tab and Space activated its native formatting control. A test of the history calculation with 60 synthetic timestamps spaced 1,000,100 microseconds apart yielded 59 intervals, median 1,000,100 and total excess 5,900 microseconds.

### What didn't work

- The initial sandboxed `node --input-type=module` Chrome launch exited with `setsockopt: Operation not permitted (1)` in Crashpad. The authorized host execution succeeded. Playwright saw no ordinary checkbox in Chrome's JSON viewer. Keyboard activation worked.

### What I learned

- A formatted screenshot describes a second transaction. The article must use the transcript of the bracketed GET for accounting, even when both return identical data.

### What was tricky to build

- After one minute the first sequence in a scan can be greater than one. Only gaps after that first retained row indicate a discontinuity within the scan.

### What warrants a second pair of eyes

- Verify the operator remained serialized against other project checks. The history reader assumes an unchanged process and service release.

### What should be done in the future

- Capture the actual guest output when the shared guest session is ready.

### Code review instructions

- Read the two scripts, then compare the snapshot values to the matching GET in the screenshot transcript. Check that the same-workload profile comparison ends before the separate screenshot begins.

### Technical details

- The host script uses the repository's playwright-core and installed Google Chrome. The Python script imports the same Studio exchange operation used for deployment.

## Step 4: Qualify Pulse and Web on Sculpt

The integrated guest accepted the request and produced exactly three provider calls. The browser read the same observations in a second request. I collected the remaining retained rows through the private operator and reconciled all successful calls with the guest Monitor.

### Prompt Context

See [the original requests](#step-1-trace-the-worker-and-its-timer).

**Assistant interpretation** — Implement the GENODE-040 JavaScript system interfaces as one observable application path.

**Inferred user intent** — Give Fleet developers native scheduling and typed interprocess communication primitives for useful JavaScript services.

**Commit (code)** — `6963912` supplied Pulse and Web. The GENODE-036 desktop integration included `0536a04` for dependency launch.

### What I did

- After receiving exclusive access to the operator, ran `bash "$tk/scripts/05-run.sh" desk36` in tmux session `pulse40` from the Genode source root. I released the socket immediately after the test. Copied the same guest's Monitor screenshot from GENODE-036, extracted the matching serial lines and retained the original JSON and browser screenshot.

### Why

- HTTP alone cannot establish the identity or isolation of the producer. The query's call count is observable independently in the manager, worker list, serial report and Monitor.

### What worked

- `GET /` returned the existing task and document summary. The unknown route returned 404. Web discovered the typed Pulse method. The profile advanced from 1 to 4 completed calls and 635 to 1,990 microseconds. The 1,355 microsecond difference matched the serial observations of 1,065, 160 and 130 microseconds. Chrome rendered the same three samples.

### What didn't work

- The intentionally malformed cursor raised `argument type` in the manager, so it did not reach Pulse. The initial transcript did not include Monitor, which was launched after my first inspection. The later Monitor screenshot includes 13 children compared to the earlier 11. A trailing shell separator after the prior test-script commit failed a follow-up directory listing. `git log` confirmed the commit had succeeded.

### What I learned

- The first 17 retained timestamps spanned 16,008,453 microseconds, with a median interval of 1,000,475.5 microseconds. The worker time domain and manager duration domain are independent. The median is descriptive for this short sequence during one launch.

### What was tricky to build

- An exhausted cursor costs a final call. The history scan required 18 calls for 17 records and a done marker. The total count of 25 comprises one direct successful call, three calls from the bracketed GET, 18 from the history scan and three from the Chrome request.

### What warrants a second pair of eyes

- The manager reports time from job assignment to reply. The observed 1,355 microseconds is not end-to-end request latency. The Monitor figures describe component-level resource use, including V8 and native state.

### What should be done in the future

- A longer test can examine fixed-rate scheduling under controlled load. The current production example uses fixed delay and no durable history.

### Code review instructions

- Review `sources/guest.txt`, `sources/history.json`, `sources/browser.txt`, `sources/serial.txt` and the two PNGs. Validate the profile delta independently of the visual output.

### Technical details

- The desk36 run used the GENODE-036 `run1.img` development disk, a qcow2 overlay, base-hw, two virtual CPUs and 12 GiB under KVM. Existing source-built standalone V8 and Blink artifacts were reused. The service binary and the application packages were built in this experiment.

## Step 5: Publish the two-worker experiment in the vault

I turned the combined evidence into a technical report for a reader who wants to implement and measure another headless JavaScript service. The article traces the native timer, handler scheduling, record checks, broker data path and HTTP request. The timing section distinguishes the fixed-delay producer from the manager's measurement of provider calls.

### Prompt Context

See [the original requests](#step-1-trace-the-worker-and-its-timer).

**Assistant interpretation** — Implement the GENODE-040 JavaScript system interfaces as one observable application path.

**Inferred user intent** — Give Fleet developers native scheduling and typed interprocess communication primitives for useful JavaScript services.

**Commit (code)** — `f9f64a9` in go-go-parc, with the guest evidence in lab commit `a96d1ac`.

### What I did

- Created `design-doc/02-reading-a-genode-timer-through-two-javascript-workers.md` with docmgr and related six source files. Copied the entire article into `Research/2026/12/18/ARTICLE - GENODE-040 - Reading a Genode timer through two JavaScript workers.md` and copied both PNG files to its `_assets` directory.

### Why

- A reader can verify the sum of the RPC intervals in the serial trace and the count in Monitor independently of the HTTP transcript. The full procedure belongs alongside the measurements.

### What worked

- Verified that the report bodies match after resolving the different relative image paths. Both asset pairs were byte-identical. All 26 link targets resolved against local source, ticket or vault files. `docmgr doctor --ticket GENODE-040` passed.

### What didn't work

- No new product failures. The source links use the public sculpt-lab main branch and depend on the integrated publication of that branch.

### What I learned

- At 68.3 seconds of manager uptime Monitor showed 31.75 MiB and 70 caps used by Pulse, 34.52 MiB and 89 caps by Web. These values describe two components and are independent of their package sizes or heap statistics.

### What was tricky to build

- The authoritative snapshot uses the component counters after history collection. The embedded screenshot was taken after the earlier operator inspection. Both views refer to the same Pulse and Web instances.

### What warrants a second pair of eyes

- Check the release's public overlay contains the linked code and ticket paths after push. The integration owner handles all pushes.

### What should be done in the future

- Retain the numeric and visual evidence with the implementation. Use the same profile bracketing if a future experiment changes the number of provider pulls.

### Code review instructions

- Read the project report in either location. Compare the summary table to the byte-identical guest Monitor image. Follow the operator script to the history JSON and profile transcript.

### Technical details

- The vault commit is scoped to the article and two images. I left unrelated modified files and historical GENODE-035 fixtures untouched.
