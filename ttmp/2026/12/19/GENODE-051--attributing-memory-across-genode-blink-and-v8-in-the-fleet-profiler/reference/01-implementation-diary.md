---
Title: Implementation diary
Ticket: GENODE-051
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Measure Fleet RAM and distinguish native backing from engine and allocator counters.
LastUpdated: 2026-12-19T15:32:31.042116292-05:00
WhatFor: Explain the private cost of a window and inspect recorded allocation evidence.
WhenToUse: Use when measuring memory across Fleet launches and shutdowns.
---

# Implementation diary

## Step 1: Establish the baseline and choose the measurement boundary

I compared the same six windows at one complete nested init report. I checked what the renderer allocates through the native API and what enters through the Genode port of libc. I kept the analysis reproducible without republishing a raw VM log.

### Prompt Context

**User prompts (verbatim)**

> okwhy does the UI eat so much memory?

> ok, well make a ticket for the profiler extension and precise measurements. Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.

> and then make a nice UI for visualization allocation results. do we trace mmap beecause that's we use for blink / v8? or do we wrap a more native allocator primitive? who uses libc / mmap?

**Assistant interpretation** — Design precise cross-layer attribution and give the intern a quantitative starting point for an allocation viewer.

**Inferred user intent** — Explain the memory cost of each window and make recorded evidence easy to inspect.

**Commit (code)** — The initial GENODE-051 research commit contains the guide, probe and input-derived tables.

### What I did

- Created GENODE-051, inspected the existing Fleet recorder and compared the two prepared V8 platform ports. Verified the packaged hashes of the local Blink executable and five direct libraries before computing their writable footprints.

### Why

- A quota, a code mapping, a pool reservation and live JavaScript data describe different things. The first requirement is to identify a measurement boundary for each.

### What worked

- Running 01-baseline.py on wired49.db reproduced 842.8828125 MiB in six windows and 1097.671875 MiB over fourteen children. Both V8 header trees accepted the syntax-only statistics probe.

### What didn't work

- Looking for a libc mem_alloc.cc file missed the implementation. The pool is in libc_mem_alloc.cc and its configuration is in internal/config.h. First-frame PA readings alone were insufficient to balance a later PD report.

### What I learned

- The V8 port has a Genode-specific whole mapping path. The ordinary malloc heap is distinct from the anonymous mapping allocator. The Blink pool and private raster use native RAM services.

### What was tricky to build

- Tasks launches twice. I matched the full report to the first launch using the epoch and serial timestamps. I kept its PA and PD sample times in separate columns.

### What warrants a second pair of eyes

- Verify the loader model against the target loader in an instrumented boot. In particular, the interpreter and plugins are outside the ELF estimate.

### What should be done in the future

- Add the Observatory tab. Validate it with stopped and relaunched children. Add native object IDs and per-phase counters for any remaining unclassified bytes.

### Code review instructions

- Run the commands in section 2 of the guide. Compare the CSV byte totals with GENODE-049 sources/resident-children.csv and inspect the LOAD rows in elf-loads.csv.

### Technical details

- Existing fixture recording on base-hw with two KVM CPUs and demand-allocated memfd. The Blink and V8 builds were from source. The image used packaged cproc libc 2026-10-27-a. The current step requires no new VM or secrets.

- Delivery succeeded. The reMarkable cloud accepted GENODE-051 Profiling Memory from Genode to Blink and V8.pdf under /ai/2026/12/19/GENODE-051. docmgr doctor passed.
