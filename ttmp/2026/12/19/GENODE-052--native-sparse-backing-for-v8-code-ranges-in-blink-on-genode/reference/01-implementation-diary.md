---
Title: Implementation diary
Ticket: GENODE-052
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/19/GENODE-052--native-sparse-backing-for-v8-code-ranges-in-blink-on-genode/scripts/01-build.sh
      Note: Package the diagnostic or normal release.
    - Path: repo://ttmp/2026/12/19/GENODE-052--native-sparse-backing-for-v8-code-ranges-in-blink-on-genode/scripts/05-export.py
      Note: Verify recorded transitions by launch.
    - Path: repo://ttmp/2026/12/19/GENODE-052--native-sparse-backing-for-v8-code-ranges-in-blink-on-genode/scripts/06-board.js
      Note: Heat maps and process totals.
    - Path: repo://ttmp/2026/12/19/GENODE-052--native-sparse-backing-for-v8-code-ranges-in-blink-on-genode/scripts/11-render.mjs
      Note: Render both Slop dashboards with recorded events.
ExternalSources: []
Summary: Keep the V8 code interval while measuring and reducing its RAM cost.
LastUpdated: 2026-12-19T16:25:56.587750311-05:00
WhatFor: Understand and reproduce explicit commitment in a Blink view.
WhenToUse: Working on executable memory and its guest measurements.
---

# Implementation diary


## Step 1: Choose the boundary and deliver the guide

The earlier experiment reduced V8 capacity to demonstrate a charge. This ticket keeps the code range intact and changes when the Genode component obtains RAM. I checked the upstream and local interfaces, the current build and the previous measurements, then wrote the guide before changing the executable.

### Prompt Context

**User prompt (verbatim)**

> create ticket + Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill). While building, make a new tap board within sculpt-mem and populate it with data and insights and stuff
>
> finally,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Additional user prompt (verbatim)**

> what kind of widget wuld you add to tap for this kind of memory / stacktrace / os kind of work?

**Assistant interpretation** — Deliver the guide first, build and evaluate native backing, then publish the comparison in Tap and the vault.

**Inferred user intent** — Keep per-window RAM proportional to the code pages that V8 actually enables while retaining independent applications.

**Commit (code)** — The previous comparison is in b73af00. This entry accompanies the design commit.

### What I did

- Created GENODE-052 with docmgr, added six tasks and related the code sites. Examined virtual memory setup, the region-map rights intersection, the base-hw pager and the existing data pool. Inspected Tap's heat, timeline, chart and table support.

### Why

- A separate Gin object can select the known reservation without altering libc or the data pool for every process.

### What worked

- Both ninja -t commands and ar t identified obj/gin/gin/v8_platform_page_allocator.o. The delivery receipt was “OK: uploaded GENODE-052 Implementing sparse executable memory for V8 on Sculpt.pdf -> /ai/2026/12/19/GENODE-052”. This confirms cloud delivery.

### What didn't work

- The sandbox's ls -l /dev/kvm reported “No such file or directory”. The authorized host runner found the KVM device and the existing console49 tmux session.

### What I learned

- Genode intersects executable rights across the outer map and inner page. The current Attached_dataspace convenience constructor uses an outer non-executable mapping.

### What was tricky to build

- The Chromium tree contains links into a prepared source directory. New changes belong in the tracked overlay and a separate build of the touched translation unit.

### What warrants a second pair of eyes

- Compare the trace of kNoAccessWillJitLater with actual subrange access before choosing the selector.

### What should be done in the future

- Record an unmodified commitment sequence. Use a heat map of the address interval for the board if the data and Tap version support it.

### Code review instructions

- Read the intern guide, then inspect the Gin methods it lists, the existing pool and GENODE-051 sources/code-range.csv.

### Technical details

- The target is the local source-built Blink window against packaged libc in a two-vCPU base-hw desktop. Use a Relay fixture and keep disk images in ignored ticket storage.

## Step 2: Record the unmodified code allocator and establish the two boards

The new recording observes Gin before it translates page permissions. The console logged a 64 MiB reservation with mode 5 and 256 KiB alignment. Atlas then made two 256 KiB units partly accessible at startup. The six windows differed in how many units they used.

**Additional user prompt (verbatim)**

> add explanatory text / tiles to the dashbaords too, so I can understand it

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Keep the original board readable, add a separate executable memory view and distinguish request size from backing.

**Inferred user intent** — Make the comparison understandable without reading the allocator sources.

**Commit (code)** — Guide and delivery in 66b6787. The diagnostic builder and board sources accompany this entry.

### What I did

- Used 01-build.sh control eager52 and 04-capture.sh eager52 in tmux. Compiled a private Gin translation unit using the actual GN command. Captured relative offset, byte length, operation and permission. The source-built control used the existing depot libc and no new reservation path. Checked ui.heat against 12 real rows and ui.md with one live query. Created sparse-code v1, then updated sculpt-memory to v4 with reading instructions and the two compatible input runs.

### Why

- An ordinary mmap trace loses the original JIT permission. The native allocator needs the exact V8 sequence. New recordings have their own schema and should not move the previous board to an incompatible default.

### What worked

- The recorded desktop opened all windows, edited Notes, stopped and relaunched Tasks. The control charged 1100.24609375 MiB at full, 926.44140625 MiB while held and 1100.71484375 MiB after relaunch. The 105 requests include Atlas and the second Tasks instance. All 14 original and four initial new panels checked successfully.

### What didn't work

- 01-build.sh control eager52 first reported “fatal error: v8_platform_page_allocator.h: No such file or directory”. The private source needs -iquote pointing to its original directory. Tap rejected “unknown command \"list\"” and suggested board ls. The saved source omitted the final newline, which made diff return 1. I checked the only difference before saving.

### What I learned

- The 256 KiB alignment also matches the range containing a two-page header, two one-page guards and a 60-page RWX code area. Desktop Notes had no access request at startup.

### What was tricky to build

- The stripped program must be restored after packing. Both app roles share its bytes. I kept the image and input hashes in ignored local storage and used a unique recorder name.

### What warrants a second pair of eyes

- The operation trace observes calls. Compare against post-operation counters in the candidate and confirm that no interval is dropped.

### What should be done in the future

- Exercise partial decommit and recommit, retained data and release. Add the measured comparison to the new board.

### Code review instructions

- Read scripts/02-overlay.py and 03-trace.h and inspect events joined to fleet_launch by name and lifetime. The previous board source is in GENODE-051/scripts/10-memory.js.

### Technical details

- Control image def126cf0a2788368f71a49ea80483ded67f2098d54d65ab8f50479bb9590f4e, KVM base-hw, 12 GiB, two CPUs, local fixture. No host provider calls.

## Step 3: Reserve executable addresses and commit individual V8 units

I built the native allocator and booted the unmodified desktop fixture. Each of the six windows got a 64 MiB address interval. Together they held ten backing objects at the full checkpoint. The ordinary uninstrumented Gin object produced similar Fleet charges.

**Additional user prompts (verbatim)**

> update the tap frequently as you go, please

> so here what am I looking at? what are thees 464 MiB? that sounds like a lot?

> and those ar emostly bitmap buffers? thats a lot of memory

The first question accompanied a screenshot of a Tap tooltip at the monitor checkpoint.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Measure and present both the reservation and its effect on the whole desktop. Explain the difference between a bar for all views and Monitor's process charge.

**Inferred user intent** — Make it possible to verify the RAM saving and inspect how much paint buffers explain.

**Commit (code)** — Native component and Gin patch in wesen/genode-sculpt 5b671e3. Prior diagnostic checkpoint 911aa47. This ticket commit updates the submodule and evidence.

### What I did

- Captured sparse52, stress52 and release52 in tmux. Changed the overlay at gin/v8_platform_page_allocator.cc and the native pool. The existing managed map for data remains non-executable. A separate executable outer attachment admits page-specific rights. The region map requests metadata only when needed. Added the SQL exporter, page test, generated-code stress test and offline renderer. Fast-forwarded the research submodule to the published revision.

### Why

- The control uses 256 KiB units. Supplying one dataspace per occupied unit limits the number of backing handles to 256 and still lets Genode detach single guard pages. The first frame of Desktop Notes reached zero code backing.

### What worked

- The native full checkpoint charged Fleet 723.80078125 MiB versus 1100.24609375 MiB initially. The ordinary source overlay boot charged 724.53125 MiB. All three boots reached full, held and repeat. Six native reservations had 2.5 MiB of RAM at full. I verified the 12 original and new checkpoint totals, then checked all six selectors in Tap's actual renderer with local exports. The original board gained explanatory tiles. The new board gained heat maps, a per-window table and a surface calculation.

### What didn't work

- The independent 07-resident.py sampler raced QEMU startup during sparse52. Line 29 reported “ValueError: not enough values to unpack (expected 1, got 0)”. Replay and SQLite host samples completed. I changed discovery to wait for the recorder's own QEMU using the existing startup guard. The stress and release runs captured independent samples. The first stress trace failed 05-export.py on Atlas at step 8. A later header was reported before the guard counter, 270336 mapped versus 262144 expected. I retained that trace locally and moved the diagnostic operation emission under the native lock before a fresh run. Tap rejected the kind bool and a method collision on e.data.length. The fixes use boolean and e.data.at('length').

### What I learned

- The monitor bar sums 463.71484375 MiB across six processes. The private rasters total 16.66259765625 MiB. A separate GUI buffer of equal payload is supplied through the GUI session. The earlier stack51 trace measured 185.09375 MiB before setting up the six GUI clients. Calendar time or import order cannot join late samples to the right instance.

### What was tricky to build

- The 09-configure.sh dry run would schedule 981 C++ compiles across unrelated generated dependencies. I used the real Ninja Gin target and refreshed the thin archive index using the GENODE-042 method. The normal release ELF had no CODE_REQ or CODE_RAM diagnostics in its recording. The existing munmap warning occurs eight times in the eager and sparse replays and needs its own investigation.

### What warrants a second pair of eyes

- V8 requests RWX for active code pages in this build. A mutex preserves native accounting but does not stop executing threads. The short fixture does not establish maximum code use. Check the page-state assumptions under concurrent compilation.

### What should be done in the future

- Validate the serialized stress trace and publish it separately from the ordinary desktop. Preserve the non-diagnostic depot binary and reproduce its digest. Write the detailed report.

### Code review instructions

- Run 05-export.py on each closed recording, then node 11-render.mjs with the Slop checkout. The SQLite extractor cross-checks the accessible page count and occupied blocks against every post-operation native sample through the selected checkpoints.

### Technical details

- The source engine used the packaged Genode libc for ordinary mappings. The diagnostic images carry separate Gin objects. The new board is sparse-code in sculpt-mem. Its charge and pixel tables use the active epoch at the checkpoint. The renderer uses Tap's own SQL compiler, SQLite schema, SVG and stylesheets offline. No provider credentials were consulted.

## Step 4: Measure six windows and publish the sparse backing results

I verified the normal desktop, the pressure workload and an uninstrumented build separately. I published the article with the comparison, page lifetime results and screen captures.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Quantify the cost at the same workload checkpoint and explain what the charts count.

**Inferred user intent** — Establish how much RAM can be saved and how much of the remaining total is attributable to visible pixels.

**Commit (code)** — Genode `5b671e3`, research `f907462`, lab `6ce4a26`, go-go-parc `92a84c2`.

### What I did

- Ran `05-export.py hot52`, `13-verify.py` and the Tap data checks. Verified 16 panels on sparse-code v7 and 14 on sculpt-memory v5. Copied the illustrated article to design-doc/02 and pushed its vault version.

### Why

- The 464 MiB tooltip describes six clients at Monitor launch. The chart needed to identify the population, units, checkpoint and charges separately.

### What worked

- The six views at full fell from 845.457 to 469.012 MiB. The uninstrumented Fleet total was 724.531 MiB. The ordinary program staged after testing has SHA-256 `ea965430fa2db63769e060a32c0e64feeebf93c95fbcc7e57f24d662485b5c12`.

### What didn't work

- A comparison saw four differing debug-link bytes. A link checker parsed `functions[k](n)` in a fenced example as a relative link. I excluded code fences before checking targets. The munmap warnings remain in both runs.

### What I learned

- At the Monitor checkpoint 16.66 MiB of private pixel payload represent 3.59% of the combined 463.715 MiB. Other samples describe overlapping byte populations. They cannot close the account by addition.

### What was tricky to build

- The stress run allocates ordinary heap objects too. I kept its PD numbers separate from the six-view desktop comparison and checked 262 code operations in the rerun.

### What warrants a second pair of eyes

- Review the RWX permissions requested by this V8 build, lifetime tests and per-window peak versus final values.

### What should be done in the future

- Measure native allocation paths and preserve source lines where compiler tables exist.

### Code review instructions

- Read the experiment table in design-doc/02, then run scripts/13-verify.py against the retained fixtures. Compare sources/verification.txt and the annotated Tap selections with the screenshots.

### Technical details

- These are two-vCPU base-hw KVM observations. 384 MiB of virtual ranges used 2.5 MiB of code backing, with 2,480 KiB accessible and 80 KiB in the allocated units outside accessible pages.
