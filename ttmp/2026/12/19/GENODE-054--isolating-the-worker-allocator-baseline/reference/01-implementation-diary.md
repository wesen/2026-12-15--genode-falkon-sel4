---
Title: Implementation diary
Ticket: GENODE-054
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/19/GENODE-054--isolating-the-worker-allocator-baseline/scripts/01-libc.sh
      Note: Rebuild the two libc variants
    - Path: repo://ttmp/2026/12/19/GENODE-054--isolating-the-worker-allocator-baseline/scripts/02-disk.sh
      Note: Route the library only to the workers
    - Path: repo://ttmp/2026/12/19/GENODE-054--isolating-the-worker-allocator-baseline/scripts/03-compare.py
      Note: Pair worker and engine counters
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T18:15:30.86345375-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary


## Step 1: Select Genode’s existing allocator for the workers

I treated the acknowledgement as permission for the first controlled experiment. The question concerns the cost of the worker before an application does much work. I kept the ordinary installed disk, graphical processes and application images intact. The new disk supplies the alternative libc to the nested workers through a specific ROM route.

The first Vault sample fell from 15,609,856 to 5,890,048 bytes. This is a reduction in the guest account, not a measurement of live JavaScript data. I started a second build with the original allocator from the exact same source package and a diagnostic run with the previous startup markers.

### Prompt Context

**User prompt (verbatim)** — “nice. what do you think the minimal component 12 MB is about? would that account actually for most of the workers heap?”

**Follow-up (verbatim)** — “ok”

**Assistant interpretation** — Test whether the library baseline accounts for most of a V8 worker’s charge.

**Inferred user intent** — Separate allocator capacity from JS heap bytes with a reversible measurement.

**Commit (code)** — Initial experiment in this checkpoint.

### What I did

- Used the staged cproc libc 2026-10-27-a, the existing weak malloc.cc slab implementation, and the unchanged source-built V8 and Blink binaries in buffer53. Reused GENODE-053 partition readback. Added a worker-only route in the private manager bundle.

### Why

- Routing a differently named ROM to the existing libc.lib.so request keeps the manager and the six UI processes on their original library.

### What worked

- Readelf shows the worker libc writable segment is 0x5d2a8 bytes before page rounding. The first worker successfully handled an RPC.

### What didn't work

- The first build without libc-jemalloc left four undefined _jemalloc_data and _jemalloc_bss symbols. I removed its state handling from the private copy of kernel.cc. The first tmux driver reported “python3: can’t open file /01-replay.py”. Passing the resolved GENODE-049 script path fixed the error.

### What I learned

- nm -D -S identified je_extents_rtree as a 0x200050-byte global in the packaged libc. In the prior trim53 recording every worker reported exactly 8 MiB for mapped plus retained.

### What was tricky to build

- An archive can still build while containing unresolved runtime references. Compare undefined names against the original library.

### What warrants a second pair of eyes

- Review worker.patch and the label-specific ROM route before the catch-all ROM route in the generated policy.

### What should be done in the future

- Complete the source-built control and compare JavaScript heap readings at identical startup stages.

### Code review instructions

- With the prepared tree, run bash 01-libc.sh slab and jemalloc separately, then bash 02-disk.sh with a fresh name and the chosen library. Use the replay command from GENODE-049 with --hold-stop.

### Technical details

- Only the existing local fixture runs. No production packages, credentials or real requests change. The allocator variant is scoped to the single-process worker workload.

## Step 2: Compare cold readiness and warm requests

The paired full runs saved 74.16 MiB across workers. The same application script produced the same V8 heap counter in both diagnostic builds. All eight workers reported an entry drop of 10,711,040 bytes. This precedes isolate creation.

I ran four additional boots in opposite order across two pairs. The slower startup signal warrants investigation. The direction of the small steady-state RPC difference reversed between pairs.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Measure whether bypassing jemalloc has a cost. Additional user prompt verbatim — “does this come at performance costs? or was jemalloc really just in the way of v8 to genode alloc”

**Inferred user intent** — Separate cold and warm performance from the RAM reduction.

**Commit (code)** — 9a46e15 and 12d5d6e

### What I did

- Built both variants from cproc and verified a full run of each. Collected stage54 startup measurements. Ran 04-status.sh and 05-stats.py.

### Why

- Do not use the first slab desktop replay for performance since compilation was still running.

### What worked

- Vault status returned the same value for each call. The manager timed 400 post-warmup requests. All 17 data panels passed on Tap.

### What didn't work

- An early invocation of 05-stats.py before completion found no readiness row for lat54c. The finished four-boot run passed.

### What I learned

- The two slab boots took 216.7 and 272.4 ms to reach ready versus 173.9 and 177.0 ms. Median RPC times overlapped.

### What was tricky to build

- Recorder readiness and guest RPC timing are separate clock intervals.

### What warrants a second pair of eyes

- Check the mapping from fixture attach and first status to the first two excluded RPCs.

### What should be done in the future

- Measure allocation-heavy and long-lived workers before considering a default change.

### Code review instructions

- Use the reproduction section of index.md. The two ordinary images remain in sources/local.

### Technical details

- The running desktop and stock package inputs are unchanged. No live providers or imported credentials were used.
