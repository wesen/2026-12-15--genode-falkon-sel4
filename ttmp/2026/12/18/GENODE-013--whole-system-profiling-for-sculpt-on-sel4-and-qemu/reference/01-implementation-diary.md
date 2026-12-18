---
Title: Implementation diary
Ticket: GENODE-013
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-18T12:53:17.40496811-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Goal

<!-- What is the purpose of this reference document? -->

## Context

<!-- Provide background context needed to use this reference -->

## Quick Reference

<!-- Provide copy/paste-ready content, API contracts, or quick-look tables -->

## Usage Examples

<!-- Show how to use this reference in practice -->

## Related

<!-- Link to related documents or resources -->

## Step 1: Join machine counters to semantic boot phases

The first boot series timed the console from QEMU launch. A second series adds structured events at Genode entry points and records host activity concurrently. The comparison changes only the VM memory backend for a given image.

### Prompt Context

**User prompts (verbatim)**

> yes, if possible start to design / implement an overall performance / profiling / inspection / reflection framework / set of tools around qemu and sel4 and genode and whatever is necesasry, so that we can gather high quality data across the board, and present it in a nice dashboards in realtime, with an elegant minimalist almost monochrome but with a subtle muted palette UI

> this will probably (well, you decide) require modifying the kernel / genode / whatever code too, in case it makes sense to gather some structured event data that can help give proper semantic concept to more lower level metrics

> btw it also looks like restic is eating a lot of cpu so maybe the unquietness of it all makes things worse? take that into account when interpreting the results, or maybe there's a way to scope the number of CPUs restic uses

> why do mappings fail in the first place...

**Assistant interpretation** — Add a local system observatory and attribute the failures as far as the evidence permits.

**Inferred user intent** — Use linked runtime measurements to decide which system changes to test next.

**Commit (code)** — The first recorder is 0699188. This checkpoint adds the design, private core build, host pressure measurements and mapping diagnostics.

### What I did

- Built a private base-sel4 core with begin and end records around untyped retyping and ROM registration. Used the same selector hook and matched all 41 entries in the control manifest. Added per-vCPU counters, host pressure totals and the backup unit's aggregate CPU use.

### Why

- The kernel returns to user space before the long delay. A core-level interval can identify what was running then. The systemd unit counter can include multiple restic worker processes.

### What worked

- In the reverse-order, low-pressure pair, the same 7,956 successful 4 KiB batches took 5.936 s with memfd and 33.450 s with demand paging. Launch to init was 8.680 and 36.670 s. Host compaction stalls changed by 0 and 8,160 respectively.

### What didn't work

- Preallocation moved much of the delay before the first console line. host02 later failed a mapping. demand01 ended after two SQLite connections contended. The recorder now serializes writes across threads. The first core build job had an unset shell path and was relaunched with the actual ticket path.

### What I learned

- Global compaction counts cannot attribute every stall to QEMU. Restic averaged 246 percent CPU since process start during one spot check. Its nice value was 10 and the user service had no quota.

### What was tricky to build

- The two paths after page structure creation could both produce the same _alloc_and_map error. Instrumented return values at PDPT, directory and page-table levels before the generic message.

### What warrants a second pair of eyes

- Check the ordinary frame selector retry separately from higher-level allocation. The backup was left untouched. Comparisons across runs depend on host conditions.

### What should be done in the future

- Correlate a failure with the new map event and rerun the dashboard tests.

### Code review instructions

- Inspect scripts/core/phases.patch and mapping.patch and the profile.py sampler under GENODE-010. The patches target only a ticket-local source copy.

### Technical details

- Counter sampling uses Linux scheduler ticks and QEMU 8.2 query-stats over a private Unix socket. The four run names host01 through host04 describe demand, memfd, memfd and demand. Only host02 was a full-frame attempt in that group.

## Step 2: Inspect live and recorded runs in Sculpt Observatory

The same SQLite file now supplies the live view, the comparison table and the event reader. When the recorder stops, the UI requests the final snapshot and keeps failed runs visible.

### Prompt Context

**User prompt** — See Step 1 for the request for a minimalist live dashboard.

**Assistant interpretation** — Correlate serial events with the Linux scheduler, KVM and backup activity.

**Inferred user intent** — Let someone inspect a pause while the guest runs and return to the same evidence later.

**Commit (code)** — This commit, under scripts/console and playbook.

### What I did

- Added a read-only Python HTTP endpoint and a React and RTK Query client with Overview, Compare and Events. Bound the service to loopback.

### Why

- Raw console output could not distinguish a busy host from a quiet guest. Live and historical data need identical units.

### What worked

- pnpm run build passed TypeScript and esbuild. The Chrome test selected phases01, compared host02, filtered PERF, opened a pause and checked the layout at 390 CSS pixels.

### What didn't work

- A failed recorder previously rolled back its final status. The UI could switch to an older successful run. The recorder now commits status before exit and the UI follows the newest capture. Automatic approval prevented an optional Prettier download.

### What I learned

- A missing backup counter must remain distinct from a zero delta. Pressure and guest CPU can rise simultaneously.

### What was tricky to build

- Polling must not reassign one run’s cached detail to a new selection. The query key includes completion status.

### What warrants a second pair of eyes

- Inspect polling overhead as the run catalog grows. Raw console events belong on the local machine.

### What should be done in the future

- Provide a small synthetic trace for testing outside this lab. The current browser test exercises actual recordings.

### Code review instructions

- Follow playbook/01-operate-the-sculpt-observatory.md, then run pnpm test. Compare sources/screenshots with the event table.

### Technical details

- The server maps validated run names to local database files and opens SQLite read-only. Pause stops client polling and leaves the writer active.

## Step 3: Separate registry failure from kernel rejection and test service budgets

I reproduced the stuck desktop in map01 and map02, instrumented the responsible branch and tested two interventions. The existing two-vCPU launcher now selects desk-budget.img with memfd. The traced image is still available for allocation research.

### Prompt Context

**User prompt** — “why do mappings fail in the first place...”

**Assistant interpretation** — Identify the exact operation that fails, then change the resource budget on its path.

**Inferred user intent** — Make the desktop start reliably and explain how much time each change saves.

**Commit (code)** — Dashboard e4f0bfe. This commit contains the experiment, analysis and default launcher.

### What I did

- Examined the registry insertion branch in the private core. Compared map01/02 with quota01/02, reserve01/02 and budget01/02. Saved the query and extracts in scripts/evidence.sh and sources. Kept the manager change as a build-time patch so ordinary Sculpt builds retain their small default.

### Why

- The original message covers both a kernel call and a Genode allocation. Adjusting CPU topology would not test that allocation.

### What worked

- The Tcl trace probe ran at copy_config return. The temporary reset patch was reversed after packing. All 41 depot hashes matched. The final image b633eb3f8298422f1a81b2cd3b57cdff4cca7776fe966c396feabe5e32aaa76a produced Web frames at 51.357 and 51.625 seconds. The dashboard observed budget01 live. Browser integration and both dry launcher paths passed.

### What didn't work

- An initial grep tried to echo the log back into itself and aborted the wrapper. I verified the staged message separately. The model-only test still requested 203118544 and 126570832 bytes and failed on its second attempt. An existing desk-cap image was protected by the packer, so I used desk-budget. The initial dry invocation continued past a mocked exec and was corrected to exit.

### What I learned

- All three traced failures reported registry RAM at 0x17c00000 in depot_rom. Setting the reset budget to 416 MiB removed RAM flushes. Increasing initial capabilities from 200 to 464 reduced CAP flushes from 18 and 17 to six each.

### What was tricky to build

- The manager rewrites the generated option on reset. Checking the model file alone is insufficient. I used positive RAM requests as an independent test, excluding the zero-RAM request for four caps in reserve02.

### What warrants a second pair of eyes

- The evidence establishes one specific failure path. Six CAP flushes remain, the two trials do not establish long-run reliability and the final GTK path was checked without opening another guest.

### What should be done in the future

- Trace ROM request and reply durations, then count refaults after each flush. Keep the backup configuration unchanged when comparing runs.

### Code review instructions

- Read design-doc/02 and run bash scripts/check-launch.sh from the lab ticket. Use the playbook for reproduction. Inspect sources/mapping-evidence.txt against the raw databases on this machine.

### Technical details

- The CSV summarizes samples through init for host metrics. Complete recordings have different dashboard averages. A read-only SQLite check through web.sqlite returned budget02 frame event 636. The next interactive run replaces this link.
