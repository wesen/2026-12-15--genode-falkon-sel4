---
Title: Implementation diary
Ticket: GENODE-059
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T19:51:17.189778944-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Define the experiment and deliver the intern guide

I combined runtime integration and reclamation into one ticket. An owner must explicitly authorize disposal. A period of inactivity cannot establish that the contents may be thrown away.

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

- Created the GENODE-059 workspace, one intern design document and this diary with docmgr. Studied the base-hw address space, the FFmpeg pager and the existing pool and code handlers.

### Why

- The previous controlled workload revealed both large idle ranges and expensive densely populated pages.

### What worked

- remarquee upload bundle reported OK for /ai/2026/12/19/GENODE-059. A miniature x86 cross compilation of __atomic_fetch_and produced lock cmpxchg.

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

## Step 2: Classify the requests before choosing the integration point

The link map for GENODE-057 identifies the function that calls mmap. I needed the original owner and access type before selecting an allocation policy. The same call site is used on behalf of several clients.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Identify the private memory a Blink renderer actually uses.

**Inferred user intent** — Shrink real reservations while respecting the allocator responsible for their lifetime.

**Commit (code)** — genode-sculpt `080eb02`

### What I did

- Added an observation point immediately before the Genode branch broadens access flags. Used the GN command for page_allocator.o and replaced one member of GENODE-055's document archive. Replayed the desktop as request59. Rebuilt the reference with paged tables and no access observer as control59.

### Why

- An ordinary post-mmap hook would only see the widened permissions. The owner's original request also gives a tag.

### What worked

- The request probe saw the V8 tag 255, hint 0, no access, flags 4098 and fd -1. The tested sizes include 128, 136, 256 and 512 KiB. The sample points to Gin's PageAllocator, which already sends code-range operations to Genode.

### What didn't work

- Starting the outer tmux session as `control59` collided with the replay's `tmux new-session -s control59` and printed `duplicate session: control59`. I reused its complete image in the distinct match59 session. `01-pa.py gin` initially reported `fatal error: v8_platform_page_allocator.h: No such file or directory` for the staged source. I supplied its existing source directory with -iquote.

### What I learned

- The private read-write class hypothesized in the guide was absent. Selecting it in libc would have affected zero of these requests. An earlier Gin boundary exposes the transitions we actually need.

### What was tricky to build

- The base archive is a thin archive. Substituting compiled object files by absolute path preserves dependencies on the existing checkout. I verified each selected object occurs exactly once and checked nm for the hook.

### What warrants a second pair of eyes

- Verify that JIT-later reservations keep their distinct call, that only no-access data is selected and that subsequent operations on ordinary addresses reach the existing implementation.

### What should be done in the future

- Measure both a data arena and a separate PartitionAlloc backing size. Compare first frame and settled samples for each.

### Code review instructions

- Read owner.patch beside 01-pa.py. Check PageTag in page_allocator.h and AllocatePages in gin/v8_platform_page_allocator.cc. Run 04-control.sh control59, then 03-run.sh control59.

### Technical details

- The installed depot and active browser build tree remain unchanged. Both .patch files are applied to copies under the ticket. The hooks use existing allocator entry points.

## Step 3: Account for active reservations and return the last backing unit

The Gin integration reuses Genode_code::apply to receive existing permission, shrink, decommit and free operations. The independent PA experiment keeps the virtual address geometry fixed and changes the RAM allocation unit.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Extend real backing and reclamation through known owners.

**Inferred user intent** — Find which policy lowers the charge paid by the whole process.

**Commit (code)** — genode-sculpt `008557b`, earlier classification in `080eb02`

### What I did

- Factored the code-range page state machine into a window parameterized by backing size and executable permission. The data instance uses 64 KiB blocks and 512 KiB slots. It accepts unplaced non-JIT reservations and falls back before ownership for other requests. Built control59, data59, fine59 and both59. Reused the 056 ELF checker on every binary.

### Why

- The largest observed direct extent is 512 KiB. Packing 128 such slots in an arena the size of the existing code reservation covers the observed 62 mappings and limits metadata. A 64 KiB block can divide both the 128 and 256 KiB observed requests. The 128 KiB PA unit tests a fourfold cap tradeoff.

### What worked

- A complete Fleet run in each variant reached the held and replacement checkpoints. The test window exercised two complete release cycles across all three owners. A retained neighbor survived, all 4096 bytes of the recommitted page were zero and the last release dropped one capability. Used RAM increased by one page on the first cycle only.

### What didn't work

- `05-owner.sh both59 data fine test` initially failed with `deducing from brace-enclosed initializer list requires #include <initializer_list>`. The base target needs no new library for this. I used a local two-element array. The sparse data build also failed its cost objective. The full checkpoint grew by 1.43 MiB and 468 capabilities against control.

### What I learned

- The V8 data-only build routed 41.31 MiB of native backing at the full sample and left 0.58 MiB of direct anonymous mappings. Its 8 MiB of cumulative returns could be reallocated. It cannot be subtracted from a snapshot.

### What was tricky to build

- The code and data windows must route releases independently of the current allocation policy. Both reject access beyond a shrunk prefix. Only code accepts executable rights. A full native slot table falls back for future allocations without moving existing ones.

### What warrants a second pair of eyes

- The test run is provisioned. The last successful page change in a multi-page request cannot guarantee atomic rollback on a quota failure. The 128 KiB route does not cover all 512 MiB at the current quota.

### What should be done in the future

- Use owner-driven pressure to see whether the best checkpoint result can be improved without migrating ordinary V8 data. Preserve the current default until testing larger workloads.

### Code review instructions

- Compare pool/code_range.h, pool/reclaim_test.h and the Gin patch. `CHECK59` is intentionally isolated to both59. Inspect `checks.txt` and the per-build ELF reports. The underlying worker application and base-hw template were fixed.

### Technical details

- The first, full, held and replacement aggregate charges in MiB were 274.37, 285.57, 236.29, 285.40 for control, and 267.23, 276.82, 229.24, 277.09 for fine. A single build launcher now replaces the three intermediate build scripts. Use `02-build.sh <label> control|request|fine|data|both|pressure|auto`.

## Step 4: Request collection explicitly and compare the pauses with the result

An owner notification tests what the runtime can safely give up on request. I measured it apart from a PartitionAlloc purge and retained an idle build with no forced collection. The two calls produced quite different results.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Complete the experiment and publish the report.

**Inferred user intent** — Make the cost of reclaim visible next to its effect on both live objects and Genode charges.

**Commit (code)** — genode-sculpt `47bd578`, lab `7ce8369`, go-go-parc `7bf9357`

### What I did

- Added the low-memory request in the live main-world script scope. A separate ReclaimAll call follows its own heap sample. I rebuilt document.o with the original GN command and deployed the fine pool with a once-only request after four observations. I exported six replays and checked the two complete cycles of the prior control.

### Why

- The renderer owns the isolate. The window thread calls it at a point between ordinary dispatches. The separate timers exclude the log calls between measurements. The automatic rate comes from the local PA normal reclaim interval and only schedules a controlled test.

### What worked

- All seven requests completed. V8 time ranged from 131.840 to 919.549 ms. The first six launches returned 6.86328125 MiB immediately. The later six-window charge was 275.05 MiB, rising to 277.64 at Repeat. The pressure run registered all key and pointer checks and both Tasks epochs. The owner-reclaim Tap board validated all six data panels and 20 parameter combinations locally.

### What didn't work

- `node .../07-render.mjs ... owner-reclaim 07-board.js` looked for the JavaScript file in GENODE-057 and failed with ENOENT. I resolved the board file separately and located sources beside the selected ticket. I reran both boards. The PA purge yielded zero additional charge change in all seven observations.

### What I learned

- The greatest drop in JS heap does not necessarily produce the greatest change in PD quota. Desktop Notes used fewer JS bytes but acquired almost 2 MiB in other storage. The immediate sum also cannot predict a later checkpoint.

### What was tricky to build

- Using F6 inside the focused window requires a separate keyboard test. The automatic replay verifies the common calls but does not inject that key. A separate manual build removes the one-time trigger.

### What warrants a second pair of eyes

- Check the charge, CPU and capability axes separately. The 2.828 seconds of run-queue delay in purge59 limits timing conclusions. The PA live bytes and the V8 object count have overlapping scope.

### What should be done in the future

- Assess the smaller PA policy with a cap-aware fallback before considering a general default. Attribute the Desktop Notes temporary growth with a targeted allocation trace.

### Code review instructions

- `08-verify.py` rechecks the 152 event export and the isolated lifecycle checks. Review `07-board.js` and compare the tables to the full screenshot. The screenshot covers fourteen Fleet children and has a different scope from the six application windows.

### Technical details

- The lab uses a persistent SQLite recorder and temporary boot media. After checking the stopped guests I removed eight scratch images and their copy-on-write overlays, recovering about 8 GiB. I kept the guest binaries, core images, SQLite files, serial streams and checked exports. The UI colleague's separate worktree and GENODE-060 files were left alone.

## Step 5: Verify manual collection and close the measurement study

The separate pressure image has the F6 binding and omits the automatic replay trigger. It provides an independent check of the unusual Desktop Notes charge increase as well as the input path.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Validate the interactive build and preserve the evidence.

**Inferred user intent** — Keep a repeatable control for future allocator or desktop changes.

**Commit (code)** — lab `1216769`, vault `10391f7` and `959aeba`, source pin `47bd578`

### What I did

- Ran `02-build.sh manual59 pressure`, staged the binary, then used `09-keys.py manual59` with the image path. Reused the script for the profiler in a separate boot. Compared the two reports with the vault copies after updating the keyboard results.

### Why

- The automatic path alone cannot exercise focus and key delivery. The repeat also checks whether a surprising counter change recurs.

### What worked

- No pressure appeared during the initial wait. F6 produced one request with 129985 microseconds of V8 time and 194 microseconds of PA time. The charge rose by 2093056 bytes. Subsequent key and pointer changes passed. Both guests exited.

### What didn't work

- No error in the keyboard trials. The F6 run reproduced the unexpected increase, so the report leaves its unmeasured owner unresolved.

### What I learned

- V8 object liveness and an operating-system charge can move in opposite directions even when the script and release boundary are fixed.

### What was tricky to build

- The screenshot includes all 14 Fleet children. Comparing that total to the view-only board requires distinguishing the six window processes and the different sample instants.

### What warrants a second pair of eyes

- Review the two diagnostic snapshots for Desktop Notes in manual59.serial. Neither the PA charge nor the anonymous extent explains all of the increase.

### What should be done in the future

- Track the individual allocations around a focused pressure call before trying to reclaim by timer.

### Code review instructions

- Run `08-verify.py`. Check `manual-keys.txt`, `profiler-keys.txt` and the two article links. Scripts reference the original local compiler products. The compact checks run independently of those products.

### Technical details

- The final owner-reclaim board on sculpt-mem has five builds, four checkpoints and a pressure table spanning seven launches. The public source overlay reproduces the pinned tree.

## Step 6: Distinguishing a possible saving from a difference between counters

I revisited the claim that a small amount of JavaScript left substantial room to reduce RAM. The earlier comparison of two libc builds for windows supplied a testable prediction. I used the existing fine-grained PartitionAlloc build to separate that prediction from the earlier experiments on V8 and graphics.

The parent reports also let me answer a different question about stopping Tasks. A drop in the total includes twelve surviving children. I kept the signed change for every survivor.

### Prompt Context

**User prompts (verbatim)**

> write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

> why do you think there is substantial room for improvement?

**Assistant interpretation** — Write the vault report, and justify or qualify the claim about remaining savings.

**Inferred user intent** — Identify an intervention that makes a measurable difference for a functioning desktop. Preserve the distinction between a smaller allocation request and lower total RAM.

**Commit (code)** — The synthesis and comparison scripts accompany this entry. The only guest change was a private Fleet manager ROM. No package or default was replaced.

### What I did

- Read the earlier 049 and 052–059 exports, diaries and source. Added `10-synthesis.py` to compare the existing view export with the raw parent reports, reassemble fourteen-child totals and join each view to its latest allocator sample. Reviewed the private libc recipe and the previous `apps55` and `view55` boots. Created `11-compare.sh` and ran it in tmux session `compare59` using the saved `fine59.img`. Only the UI branch in the manager gained a ROM route.

### Why

- A 46 MiB charge and roughly 3 MiB of used JavaScript describe different levels of accounting. The earlier 53.37 MiB difference across windows warranted a replication on the newer layout. Reversing the order for the second pair gives each treatment the same mean place in the four-boot sequence.

### What worked

- Checked the renderer against the saved build with `cmp` and both actual libc binaries with `readelf`. The stock library in the image also matched its staged version. The recorder schema probe confirmed that the existing ready-window view filters by launch and presentation. The first pair of boots completed input, stop and restart.

### What didn't work

- In the sandbox a plain SQLite `mode=ro` open of `slab59a.db` yielded `sqlite3.OperationalError: unable to open database file`. An immutable read of the finished database worked. The first `python3 -B "$s59/12-compare.py"` invocation stopped at `AssertionError: jem59b` because its WAL was still present. Wait for the recorder to finish. A live database cannot be inspected this way.

### What I learned

- For the original 128 KiB experiment Tasks held 50.879 MiB, the survivors contracted by 2.453 MiB, and the net drop was 53.332 MiB. For the combined path the survivors grew instead. Separating both terms makes the sign and the effect size explicit.

### What was tricky to build

- The staged package can differ from what was actually booted. The script reads the private image partition to recover the exact manager, renderer and both libraries. A missing mallctl on the slab run produces zero placeholders. The compact export stores a null for those statistics.

### What warrants a second pair of eyes

- Check that the two images change only the manager route at the package level. A replacement library changes the ELF load and allocator internals together. They cannot be treated as independent measurements.

### What should be done in the future

- Compare the charges again after the desktop returns to six windows. Use the paired boot results to decide how strongly to describe the evidence.

### Code review instructions

- Read `scripts/10-synthesis.py` through `12-compare.py` and the `full`, `held`, `repeat` samples. Inspect `sources/local/routing/{control,view}.js` locally. The raw guest disks and recorder files remain local.

### Technical details

- Private x86-64 base-hw replay, two vCPUs, 12,288 MiB guest RAM, fixture bridge. Trial order was slab59a, jem59a, jem59b, slab59b. Each session used its own overlay. The isolated worker library has the weak malloc symbol and the stock cproc library has the global definition.
