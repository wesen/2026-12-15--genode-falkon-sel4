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

## Step 4: Resolve first-frame mapping stacks and deploy the Tap board

The next diagnostic boot captured the code paths above the PartitionAlloc page allocator. All six windows requested a 64 MiB code range through Gin while their isolates initialized. I checked that the board can compare these calls without assigning cumulative mapping traffic to the live heap.

### Prompt Context

**User prompts (verbatim)**

> can you trace the alocations back to what in blink does them, and why?

> use slop.f.scapegoat.dev (this machine's systemd slop, basically)

> you can of course adapt the board to make it fit our undertaking

The intervening user message included the Tap memory-dashboard walkthrough. It supplied the run, batch, board check, board save and contract examples used below.

**Assistant interpretation** — Resolve the engine-level reason for each important request, then present the measured results using the local Slop Tap service.

**Inferred user intent** — Make the same evidence independently explorable in both dashboards.

**Commit (code)** — The Observatory tab shipped in 9c76a7a. This entry accompanies the stack probe and Tap integration.

### What I did

- Used the Genode frame-pointer walker to capture up to 18 relative program offsets per request. Kept the symbol-bearing Blink ELF on disk. Tested addr2line on the wrapper and validated the stripped executable hash against the image before resolving stacks. Added the fleet_map_stacks table after the SQLite recorder finished.

### Why

- Knowing the direct caller was insufficient. Gin delegates V8 page requests to PartitionAlloc. The stack distinguishes a code-range reservation, read-only snapshot pages, ordinary V8 heap chunks and cppgc allocations.

### What worked

- Collected every successful intercepted call through the first frame in seven lifetimes. The counts were 69, 43, 50, 49, 49, 50 and 49. Verified 310 calls against both summary counters for the six simultaneous windows. All 12 Tap panels returned data for each of the six choices on the private sculpt-mem store. The saved board is sculpt-memory version 2.

### What didn't work

- A malformed quotation on a symbol check interrupted packaging after the diagnostic ELF was linked. I repaired the script, staged the exact linked ELF with the strip and debuglink commands from repos/base/mk/prg.mk, repacked with the normal tool and compared the result with the retained binary. A second issue was a Python emit parameter named kind shadowing a mapping field. I renamed it event_type. The UI test selector initially counted allocation sites as applications and now scopes the count to the applications panel.

### What I learned

- The 64 MiB request comes from CodeRange::InitReservation. V8 requests a contiguous virtual interval. The Genode PA branch adds PROT_EXEC before mmap, so the zero raw PROT_NONE counter cannot answer the original reservation question.

### What was tricky to build

- The 232-byte log payload limits stack depth. 331 of 359 call chains reached the limit. The useful inner frames survived. Exported pathways mark missing outer callers. All raw stack offsets and images stay in ignored local storage.

### What warrants a second pair of eyes

- The dashboard explains intercepted requests. Native object accounting still needs a separate probe. Confirm allocator behavior in the packaged libc before quoting recoverable memory. Verify the independent standalone worker in another boot.

### What should be done in the future

- Keep native dataspace identities, teardown reconciliation and controlled backing experiments open. Compare the original and diagnostic runs in matched conditions before drawing timing conclusions.

### Code review instructions

- Inspect the ticket scripts in numerical order. Run 08-symbolize.py stack51 from the prepared Genode root, then 09-events.py stack51 and 06-console.mjs 8749 stack51. Run slop --server https://slop.f.scapegoat.dev on sculpt-mem board check sculpt-memory --data.

### Technical details

- Image aecc752a7dd237dda3d4cb9417178e86a6d71bf2b0309079eaad45ec1d9ac84e, two vCPUs, base-hw, synthetic Relay, local source engine, depot libc. Tap received 398 phase, window, request, caller and report records followed by 100 smaps observations. The API returned 401 without authentication. No console logs, user text, pointers, environment variables or credentials were exported.

## Step 5: Measure the code range with a second KVM boot

The stack resolved the purpose of the request. The next question was whether changing the requested capacity would also change Genode's charge. I held the application fixture and probes constant and changed one isolate constraint in a separate diagnostic image.

The prediction was 32 MiB per window during platform startup if the reservation required its entire size in backing. The largest difference between prediction and measurement was one page. The later full desktop is a useful second observation because it includes further activity after the first frame.

### Prompt Context

**User prompt (verbatim)**

> if we were to get rid of the libc detour, and expose the genode allocator to the chromium blink v8 setup, would we be able to reduce the memory allocations? like what is the 64 MB code space for, for eac view?

**Assistant interpretation** — Identify why each view asks for code space, separate capacity from physical cost and measure how much an allocator change might matter.

**Inferred user intent** — Keep independent views affordable while preserving the current rendering and execution model.

**Commit (code)** — The first symbolized recording is in 00bcee0. The public probe and results are in wesen/sculpt-lab at 0ebcf6c and 0e0040e. The illustrated go-go-parc article is in 6d944df. This entry accompanies the paired recording in the ticket repository.

### What I did

- Read the Genode branch in V8's globals.h, the heap setup and code range logic, and Gin's page allocator. Added a private build of isolate_holder.cc to 07-tag-callers.py with a 32 MiB constraint after ConfigureDefaults. Modified 04-build.sh, 05-capture.sh and 08-symbolize.py to keep each image and matching ELF distinct. Replayed half51 and exported the same six event types to Tap.
- Added 11-compare.py to match the original child epochs at full desktop and subtract charge readings at the HTML checkpoint from those at platform completion. Wrote the results and updated 10-memory.js with two cross-run panels. Saved desktop and mobile screenshots for the baseline and a second desktop image for the modified run.

### Why

- Removing libc and doing pd.alloc_ram for the entire interval would still obtain and clear a backing object. Varying only the requested size tests whether the issue is large enough to justify separating address reservation from RAM allocation.

### What worked

- Both boots passed the window and service lifecycle fixture, with the same 254.79 MiB in worker charges at full desktop. The early sum moved by 191.996 MiB. Full views moved from 848.00 to 658.30 MiB. Stopping Tasks reduced the Fleet difference to 158.02 MiB and relaunch restored it to 189.76 MiB.
- Tap v3 has 14 populated panels. Replayed 06-console.mjs against both recordings on desktop and mobile. The article's Python example confirmed six original requests summing to 384 MiB. The normal binary was restored. Both VMs stopped.

### What didn't work

- The full desktop amount differs from the exact six times 32 MiB prediction. Monitor alone saved 29.75 MiB at that later sample. The trace does not identify all intervening changes. The host difference was larger at 220.87 MiB and includes the shell outside Fleet.

### What I learned

- The platform growth in every window tracks the code range to within 4,096 bytes. V8 can use a contiguous range for relative code addresses without having emitted anywhere near the reservation's size. This experiment measured the PD cost. It did not measure which pages contain useful instructions.

### What was tricky to build

- A restarted Tasks window reuses its logical name. I used the epoch from the full report and excluded later events when pairing requests. I kept the matching stripped executable digest check for each ELF and separated host timestamps from Tap's import clock.

### What warrants a second pair of eyes

- Review why the port adds executable permission before anonymous mmap. Check which permission and discard transitions the specific V8 build performs before introducing sparse backing. The normal desktop still has the original limit. A short desktop fixture cannot establish safe long-term code capacity.

### What should be done in the future

- Instrument per-range permission changes, peak committed bytes and releases. Trace native dataspace identity and recorder overhead separately. Test long-running code generation before considering any default change.

### Code review instructions

- See [the paired experiment](../design-doc/02-tracing-a-64-mib-allocation-from-blink-to-genode.md) and [measurements in bytes](../sources/code-range.csv). Compare [Relay at 64 MiB](../sources/screenshots/allocations.png) and [Relay at 32 MiB](../sources/screenshots/half.png). From the Genode tree run python3 -B "$T/scripts/11-compare.py" stack51 half51 with T set to the ticket root and the two closed recordings present.

### Technical details

- base-hw, two virtual CPUs, KVM, 12 GiB guest. Image digests were aecc752a7dd237dda3d4cb9417178e86a6d71bf2b0309079eaad45ec1d9ac84e and 87bc9dd633f641763a8605cd76cddb44719ea8bbafe62be7856674f1a1d96265. The [Tap board](https://apps.slop.f.scapegoat.dev/sculpt-mem/#/b/sculpt-memory) has 498 events for stack51 and 495 for half51. The default selection is the latest run and Relay.
