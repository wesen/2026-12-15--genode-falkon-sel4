---
Title: Implementation diary
Ticket: GENODE-017
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T14:51:09.498037574-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Measure ROM reuse in the deployed Fleet graph

I resumed the startup investigation with the current Fleet image. A diagnostic server proved that the previous separate Atlas and Blink binaries occupy different cache objects.

### Prompt Context

**User prompt** — See GENODE-049 implementation diary, Step 1.

**Assistant interpretation** — Determine the amount of existing code sharing.

**Inferred user intent** — Avoid duplicating Chromium code when starting another process.

**Commit (code)** — Genode 7c32875.

### What I did

- Built scripts/02-trace.sh on the GENODE-015 normal transfer probe, with a per-cache allocation ordinal logged when a sealed dataspace is returned.

### Why

- Two processes can see different local names for a shared object. The service allocating that object is the appropriate observer.

### What worked

- The build emitted `Staged transfer probe 302321c41887a0aabd74f3aa2f7ca9e605ccd85df5ee43afb7abbadd0ea8b5cc` and image readback passed. GENODE-049 desk49 booted it.

### What didn't work

- No probe build failure. Output includes repeated requests, so counting log lines overstates memory.

### What I learned

- The first blink_window fill spent 1097338296 of 1168238940 ticks waiting for replies. Those ticks include service and scheduling delay.

### What was tricky to build

- The packer stages sources before building the boot image. Inject the probe only at the archived build_core hook, leaving the normal pack unaffected.

### What warrants a second pair of eyes

- Review the ordinal scope per server and boot. Compare ROM paths, bytes and references with the loader source.

### What should be done in the future

- Unify the Atlas and Blink load path and validate with the same guest replay. Continue deeper packet work separately.

### Code review instructions

- Run bash scripts/02-trace.sh from a staged Fleet worktree. Inspect the executable path changes in GENODE-049.

### Technical details

- The existing source-built standalone V8 and Blink archives remain separate. This observation does not establish seL4 timings.
