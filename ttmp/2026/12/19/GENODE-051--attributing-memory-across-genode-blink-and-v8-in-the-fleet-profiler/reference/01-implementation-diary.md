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

## Step 2: Measure the guest and hold the stopped state

I built a diagnostic image from the same local Blink source. The extra measurements combine native account readings with successful POSIX requests and the engine's own JS and C++ heap counters.

### Prompt Context

**User prompt (verbatim)**

> and then make a nice UI for visualization allocation results. do we trace mmap beecause that's we use for blink / v8? or do we wrap a more native allocator primitive? who uses libc / mmap?

**Assistant interpretation** — Give the visualization actual allocation observations and establish which paths need more attribution.

**Inferred user intent** — Separate engine memory from avoidable startup overhead before optimizing.

**Commit (code)** — The preceding guide and baseline are in 0e3e785. This entry accompanies the guest probe commit.

### What I did

- Tested --wrap with genode-x86-gcc and checked nm for __wrap_mmap. Added phase and heap observations, rebuilt the thin Blink archive, linked and packed a disposable diagnostic image. Added --hold-stop to the GENODE-049 replay to keep the stopped state for its existing idle interval.

### Why

- Capturing only after first paint would conceal the largest change. A dedicated observation after StartPlatform isolates shared initialization work from document creation.

### What worked

- The diagnostic image 24dfe5374c81cc25369e1c28ee7c46f3246e6be21698cfab1caf73396e8040bf booted under KVM. All six first launches had 70,385,664 anonymous bytes at platform initialization, zero PROT_NONE bytes and 10,960,896 file-backed request bytes. The TS console could read the WAL while the guest ran.

### What didn't work

- The initial build attempted to copy document.cc over itself. The GN genode directory was a symlink. I changed the staging step to check file identity. The fixture's esbuild metadata warnings about imports were nonfatal. The replay reached PASS alloc51 complete.

### What I learned

- The first Relay frame used 4,074,000 V8 heap bytes. Its process already had 123,625,472 charged bytes at platform initialization. A small heap and high RAM use can coexist in this build.

### What was tricky to build

- The cumulative request counters include successful calls that might already have been unmapped. The wrapper cannot see libc-internal mappings. The counters are read at phase boundaries without stopping all renderer threads.

### What warrants a second pair of eyes

- Review the distinction between used_heap_size, total_heap_size and PD RAM. Confirm that both the conditional CppHeap path and absent observations are handled correctly.

### What should be done in the future

- Separate mapping call sites by compiled object so we can identify which subsystem initiated the recurring requests. Keep full core object attribution on the open task list.

### Code review instructions

- Inspect scripts/03-probe.patch, 04-build.sh and 05-capture.sh. Verify a clean Genode worktree after the restoration trap and compare the original executable SHA-256 with sources/elf-loads.csv.

### Technical details

- Two vCPUs on base-hw, 12288 MiB memfd, fixture-only, no live model calls. The restored blink_window hash was 8076303f5bcd8932f6af82c3b04014798f787df372eec99f11ec0c756ef316b5. All images and raw logs stayed in ignored on-disk directories.

## Step 3: Add the Observatory allocation inspector and distinguish direct mmap callers

I extended the console and compared the launch, stop, held and relaunch reports against the Linux guest-memory mapping. I also relinked copies of the objects with direct mmap imports to measure the volume per object group.

### Prompt Context

**User prompts (verbatim)**

> and then make a nice UI for visualization allocation results. do we trace mmap beecause that's we use for blink / v8? or do we wrap a more native allocator primitive? who uses libc / mmap?

> can you trace the alocations back to what in blink does them, and why?

**Assistant interpretation** — Add useful navigation and determine who calls the memory interface.

**Inferred user intent** — Move from a high charge to a repeatable observation of the underlying calls.

**Commit (code)** — Guest measurements are in 6e767ad and object attribution in ebdc6d3. The console accompanies this entry.

### What I did

- Added the Allocations tab to GENODE-013. All queries run in a read-only SQLite snapshot. Grouped disjoint window and worker charges by epoch and kept PA, native and heap counters separate. Added a drill-down from each phase to its console record.

### Why

- Grouping purely by child name would allow epoch 4 to contaminate Tasks epoch 9. The archived runs have different kinds of evidence.

### What worked

- The full report in alloc51 was 1097.789 MiB. The stopped report was 925.391 MiB. The ten stopped memfd_Rss observations all reported 1901.191 MiB. The private diagnostic thin archive contained 20 renamed mmap imports. The tagged51 replay identified PartitionAlloc as the direct caller for the entire 67.125 MiB anonymous volume at platform setup.

### What didn't work

- The first test ran while the final repeat checkpoint was arriving. I made it wait for that record. The old dashboard test expected nine launches in the incomplete trace49 run. The completed cache49 replay has all nine and passes. Editing the runner while tagged51 was finishing broke its final wait command. I confirmed the finished row, all reports and 109 sampler file lines independently.

### What I learned

- Genode adds PROT_EXEC before calling mmap in the generic PA page allocator. Counting literal PROT_NONE requests at this layer cannot establish the absence of earlier no-access reservations.

### What was tricky to build

- Both archives contain thousands of members. I tested objcopy on a copy of platform-posix.o and verified its import with nm. ar needed absolute member paths to resolve the temporary archive outside the GN directory.

### What warrants a second pair of eyes

- Keep the distinction between the direct object and its caller. A V8 page request can pass through Gin and be counted under PartitionAlloc.

### What should be done in the future

- Capture bounded call stacks to resolve the requesters and present the results in Tap.

### Code review instructions

- Run pnpm run build under the console directory. Run node scripts/06-console.mjs 8749 tagged51 and GENODE-049 scripts/04-console.mjs cache49 8749. Check the narrow screen and application selection.

### Technical details

- Used the existing RTK Query store and loopback API. The screenshots under sources/screenshots show the allocations, relaunch and mobile layout. The server runs in the existing console49 tmux session on port 8749.
