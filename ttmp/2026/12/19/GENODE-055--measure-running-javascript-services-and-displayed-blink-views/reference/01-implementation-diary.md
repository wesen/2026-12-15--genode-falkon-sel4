---
Title: Implementation diary
Ticket: GENODE-055
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/19/GENODE-055--measure-running-javascript-services-and-displayed-blink-views/scripts/04-export.py
      Note: Checkpoint selection by child and epoch
    - Path: repo://ttmp/2026/12/19/GENODE-055--measure-running-javascript-services-and-displayed-blink-views/scripts/07-account.py
      Note: Native allocation accounting
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T18:36:17.560646204-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary


## Step 1: Follow a worker through initialization and a window through presentation

I published the worker allocation study in go-go-parc before altering Fleet. Its 418,240-byte heap observation precedes the arrival of the application's package. I added observations to the real worker isolate and Blink's document isolate. The recorder can now tell us how much heap each has while the desktop is running.

The first complete replay reported 4.16 MiB used across the eight running workers and 17.62 MiB across six graphical components. Each graphical process has a separate first-refresh observation and later timer observations. The follow-up comparison changed only the UI's libc route and saved 53.37 MiB at full.

### Prompt Context

**User prompt (verbatim)**

> ok,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).
>
> TThen, let's use slab by default for v8, and let's now turn our attention to blink windows
>
> ok please measure the full JS heap I guess? and make sure we also measure the ui heap once the UI is actually displayed?
>
> so what's in the other 95% ??

**Assistant interpretation** — Make the tested slab implementation standard for Fleet workers. Attribute actual running memory separately for workers and views.

**Inferred user intent** — Separate the cost of the shared bootstrap, the loaded service and the displayed HTML. Keep the rendering experiment independent.

**Commit (code)** — 94933e3 (go-go-parc), 274c445 and 958a5eb (Genode)

### What I did

- Integrated the cproc private slab build into the normal Fleet package stage. Updated the launcher to use an independent image and overlay. Reused the GN object command and private thin archive technique from GENODE-052. Added conditional JSHEAP observations and extended the shared SQLite recorder.

### Why

- Timing after app preparation matters. Match every sample by its launch epoch, then require a completed worker or initial presentation and use the replay idle interval.

### What worked

- apps55 and view55 passed keyboard, pointer, stop and restart checks. Every window produced a sample after refresh. The new stage matched the old tested manager and the sorted manifest.

### What didn't work

- The first heap55 boot reported illegal READ at address 0x0 in the manager. addr2line located the Agent constructor. A signal handler used env before initialization. Moving the diagnostic fields after env and engine fixed it. An automatic review prevented a mistaken profiler file overwrite when an unexpanded path produced a cat error. I applied a checked insertion to the actual file instead. The unsorted manifest comparison also caught a harmless ordering change.

### What I learned

- The used-heap number includes uncollected objects. The external, malloced and physical counters can overlap other categories. A first framebuffer refresh cannot establish that a particular monitor pixel was physically scanned out.

### What was tricky to build

- Rebuilding the default Chromium graph would have scheduled 1,896 steps. Only the document object changes for this probe. The JS service sampler has its own timer so the alarm protocol is untouched.

### What warrants a second pair of eyes

- Verify the selected sample is after app readiness, before its retirement and inside the corresponding idle interval. Confirm the paired measurements use the same buffered presentation strategy.

### What should be done in the future

- Account for native backing with a separate core-instrumented image. Keep window slabs experimental until real device and prolonged interactive workloads are tested.

### Code review instructions

- Review scripts 01 through 06 and the default route in workspace/studio/fleet/policy.js. Follow the worker data from Agent::sample_heap and the window data from blink_heap_sample to fleet_db.py.

### Technical details

- Engine binaries are source builds. The alternative library is rebuilt from the cproc archive. The tests use the existing fixture in a two-vCPU base-hw guest. No live model credentials are involved.

## Step 2: Trace backing costs after the first frame

I compared the running isolate statistics with a separate core grant capture and allocator counters. The largest measured expense was the capacity of the six separate jemalloc instances.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Account for the difference between V8 used bytes and total protection-domain charges.

**Inferred user intent** — Find which costs can be reduced without changing the applications.

**Commit (code)** — Genode 958a5eb and research d3ac701, followed by the accounting and publication commit.

### What I did

- Matched the last six full-checkpoint UI readings with CAPACITY, PA, ANON and CODE_BACKED records. Compared page-rounded writable segment sizes and raster geometry with live core grants. Published the running-heaps dashboard in sculpt-mem.

### Why

- A heap reading cannot tell us who provides its backing. Additional native counters expose the cost of allocator policies and private writable pages.

### What worked

- The full capture accounted for 311.30 MiB of window charges including a 53.97 MiB residual. All ten data panels passed checks. The browser renderer visited all nine selections. The default launcher booted to Relay from a fresh overlay and the guest stopped cleanly.

### What didn't work

- A simple subtraction cannot assign JS objects to individual OS mappings. The direct call wrappers miss calls that do not pass through the executable link boundary.

### What I learned

- The six private ELF loads alone cost 69.94 MiB. Routing slabs into the windows saved 53.37 MiB in a separate experiment with comparable JS usage.

### What was tricky to build

- Matching a window by name alone would merge Tasks lifetimes. The test exercises ready times and retirement across launches.

### What warrants a second pair of eyes

- Check the grant ordinal assumptions in 07-account.py against any changed loader. Treat the residual as signed and inspect intersections before attributing it.

### What should be done in the future

- Stress the window allocator with longer editing, scrolling and repeated launches. Measure tail latency and determine which writable segments could be split.

### Code review instructions

- Run python3 -B on GENODE-049/scripts/02-test.py. All three tests passed. Review the aggregate rows in sources/native55-backing.ndjson and compare the two full desktop screenshots.

### Technical details

- Eight workers plus six views at full and repeat, seven workers plus five views at held. The added probes are compile-time options. The release seed uses the buffered template.
