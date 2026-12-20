---
Title: Implementation diary
Ticket: GENODE-057
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T19:51:17.142307311-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Define the experiment and deliver the intern guide

I combined the proposed page profiler and sparse memory service work. The two capabilities need independent controls. A build can use demand backing without maintaining any page activity statistics.

### Prompt Context

**User prompts (verbatim)**

ok. Create the tickets and docs now.

Then, implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

when done with a ticket,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
 Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Consolidate the proposed four topics into two substantial tickets and report after each.

**Inferred user intent** — Use the measured costs of a real desktop to select policies and keep the default guest functional.

**Commit (code)** — Starting point 7f7105d in Genode and fca3aa4 in the lab.

### What I did

- Created the GENODE-057 workspace, one intern design document and this diary with docmgr. Studied the base-hw address space, the FFmpeg pager and the existing pool and code handlers.

### Why

- The previous controlled workload revealed both large idle ranges and expensive densely populated pages.

### What worked

- remarquee upload bundle reported OK for /ai/2026/12/19/GENODE-057. A miniature x86 cross compilation of __atomic_fetch_and produced lock cmpxchg.

### What didn't work

- No delivery errors. The first search also found nested VM descriptors in hpt.h. Those are for a different translation level.

### What I learned

- The user translation tables live under base-hw/src/include/hw/spec/x86_64 and inherit the base CPU templates.

### What was tricky to build

- The same process uses multiple allocation mechanisms and the heap is contained inside them.

### What warrants a second pair of eyes

- Check the granularity, mapping ownership and capability budget of each candidate.

### What should be done in the future

- Run a private two-vCPU Linux-hosted KVM guest with the standard fixture.

### Code review instructions

- Read the design document and follow the source references from the application into core.

### Technical details

- Prepared PC source checkout and cproc libraries. No guest builds yet for this ticket.

## Step 2: Read the x86 translation state and exercise the baseline

The native PD extension is available only in the instrumented PC core. I used one view to validate the hardware flags and six applications to measure the cost. The same Fleet script installed the fixtures and drove their input.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Make observation optional and measure its cost.

**Inferred user intent** — Distinguish memory charged to a window from the pages it actually references.

**Commit (code)** — genode-sculpt `44ea82e`

### What I did

- Built core with `01-core.sh`, linked a replay client with `02-window.sh access57 replay`, staged a copy of the disk and ran `03-run.sh access57`. Recorded the ordinary desktop as `base57` and started a client without automatic scans as `off57`.

### Why

- Use the PD lock for table traversal, hardware-safe updates to the flags and the kernel's cross-CPU invalidation path. Count terminal 4 KiB mappings separately from large blocks.

### What worked

- The fixture returned `before=0 read=3 write=7 third=0 quiet=1 again=7`. A second Tasks launch completed. The first Relay interval includes 23,023 present pages, 21,283 accessed and 12,600 dirty. The next interval shows 4,850 accessed and 1,619 dirty.

### What didn't work

- `01-core.sh` initially tried `/usr/local/genode/tool/25.05/bin/genode-x86-g++: No such file or directory`. Passing CROSS_DEV_PREFIX on make exposed `enumerated and non-enumerated type in conditional expression` in the mask, fixed with A::EMPTY. The first window build reported `use of deleted function Genode::print(Output&, char*)` and needed a const string. The first image stage ran before grants.img existed and reported `The specified file does not exist!`. I waited for the readback check and reran just the staging command.

### What I learned

- The 62 direct mappings intersecting Relay leaf tables all resolve to `SystemAllocPagesInternal` at the return PC 0x27ce601. The link map locates its start at 0x27ce57a.

### What was tricky to build

- A reset across multiple RPCs has a different boundary for each row. Console output dominates the detailed capture. The first build made 1,789 calls per sweep.

### What warrants a second pair of eyes

- Check `visit_leaves`, user-only filtering and `pd_invalidate_tlb` against the hardware-specific descriptors. Wall time includes time waiting on the host.

### What should be done in the future

- Coalesce adjacent empty directory entries and compare with the original core using the same client binary.

### Code review instructions

- Review `git show 44ea82e` and match the ADTEST line to `Monitor::check`. Run `02-window.sh off57` without the replay argument to keep sampling dormant.

### Technical details

- F7 reads, F8 reads and clears, F9 toggles periodic summaries and F10 selects a cadence of four or sixteen 250 ms pulses. The normal build omits these controls.

## Step 3: Factor the sparse service and check the measurement offline

I kept the policy experiment on the ordinary base-hw kernel. Its controlled writes provide a check independent of the optional hardware observer.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Measure the observer and implement broader demand allocation.

**Inferred user intent** — Make the precision and cost of the measurements inspectable alongside the policy tests.

**Commit (code)** — genode-sculpt `219e169` and `4783776`, lab pin `4ea7ec7`

### What I did

- Moved managed ranges to `services/include/sparse_memory.h`, added shared-zero reads, protected templates, bounded runs of adjacent writes and explicit complete-unit discard. Replayed `sparse57` with the ordinary kernel and reran the same activity executable as `skip57` after coalescing absent descriptors.

### Why

- A source dataspace can be retained unchanged while a writable alias is substituted in exactly one subregion. Releasing partial units could affect a live neighbor, so that operation is declined.

### What worked

- Both alias controls observed zero private bytes on the reads, 8192 after writes and 4096 after a release and a read. Six faults supplied the same 17 written pages as seventeen single faults. Median summary latency over twelve non-detail samples moved from 49.3418 to 5.6267 ms.

### What didn't work

- `04-sparse.sh sparse57` initially reported `reference to Service is ambiguous`. I qualified Sparse_memory::Service. The singleton template also elicited an array bounds warning about the consecutive run loop, so the final source makes the pages>1 condition explicit. The build for the next ticket exercises the revised header. Slop warned that pages57 was never started. The 231 records carry an explicit run name. The resulting board check returned five populated panels.

### What I learned

- The interval sample of Relay had 4,850 accessed translations. Its raw per-cell counts and anonymous subranges reconcile independently to the summaries. The mode without automatic calls emitted zero AD records.

### What was tricky to build

- There are two Tasks instances. SQLite joins select the last launch of the same component before each log record. Host CPU seconds vary with scheduling and the recording interval.

### What warrants a second pair of eyes

- Review cleanup after a failed grant. The prototype assumes adequate provisioned quota and reports the error on the pager thread. It cannot yet resolve a suspended client after resource exhaustion.

### What should be done in the future

- Classify the allocator request before the Genode port widens its access mask. GENODE-059 owns that experiment.

### Code review instructions

- Run `python3 -B scripts/08-verify.py` in this ticket and compare `controls.txt` with `table_pages.h`. Inspect `06-board.js` with each phase. All nine panels rendered including 96 heat cells in each phase.

### Technical details

- The first core is built at 44ea82e. Preserve its image as initial.img before rebuilding at 4783776. Use the access57 executable on both cores. The app-specific map is local. Raw logs stay in the GENODE-010 recorder and GENODE-049 working directory.

## Step 4: Exercise the dormant client from the desktop

The last integration test ran the original off57 disk again under a fresh name. The window started with periodic measurement disabled and received ordinary QEMU keyboard events.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Verify the user-operated observer.

**Inferred user intent** — Demonstrate manual observation independently from the automatic replay.

**Commit (code)** — genode-sculpt `44ea82e`, test harness in lab `1216769`, initial vault article `56eead6`

### What I did

- Ran GENODE-059/scripts/09-keys.py hotkeys57 on the off57 disk. The fixture focused Desktop Notes and sent F7, F8, F10, F9 and F9. I preserved the compact trace alongside the sibling keyboard test.

### Why

- The original comparison recorded no calls on this image, so the identical executable can also prove that the controls enable work only when requested.

### What worked

- I observed a read, a reset, a change from four to sixteen pulses, one automatic reset and a final periodic=0 record. The fixture then observed both normal input regions change and exited QEMU.

### What didn't work

- No failure in this control. It uses the first core, so the 1,789 calls should not be used for the optimized timing comparison.

### What I learned

- The interactive path and the automatic mode require separate measurements.

### What was tricky to build

- A periodic summary intentionally omits the large detail rows. The log parser waits for its independent timing event before toggling the mode back off.

### What warrants a second pair of eyes

- The test uses a focused view. There is no privileged remote sampling path for other applications.

### What should be done in the future

- Consider shortening the detailed output before attempting continuous tracing.

### Code review instructions

- Inspect GENODE-059/sources/profiler-keys.txt and compare its three ADTIME records to Monitor::input and Monitor::timer.

### Technical details

- The final overlay was verified in a clean checkout. The lab and public copies of the shared board renderer resolve their input data relative to the selected board.
