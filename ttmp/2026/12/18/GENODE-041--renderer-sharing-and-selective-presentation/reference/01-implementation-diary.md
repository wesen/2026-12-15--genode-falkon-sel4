---
Title: Implementation diary
Ticket: GENODE-041
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Design, delivery, implementation and measurements for GENODE-041."
LastUpdated: 2026-12-18T21:34:32.866842745-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Establish the reference, frame the design and deliver the guide

The existing desktop already reuses immutable assets and the same executable. Its renderer and callbacks address one document per process. Keeping those clients independent makes it possible to compare the backing allocation of the same application before and after a change. The full-frame client also permits a direct byte count for an identical series of presentations.

### Prompt Context

> ok, create the tickets 036-041 and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable. (for each ticket).
>
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

> after each ticket, wr write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Trace Blink allocation and display paths, preserve usable applications and produce reproducible evidence for ticket 041.

**Inferred user intent** — Make the multi-application desktop less expensive and leave clear technical instructions for another engineer.

**Commit (code)** — Baseline cf19161. This step only changes ticket material.

### What I did

- Read the single-document renderer, the native window and the Chromium pool implementation.
- Checked the historical measurements and wrote an intern guide with architecture diagrams, algorithms, interfaces, alternatives and an experimental plan.
- Related three source files with docmgr and uploaded the guide to reMarkable.

### Why

- Sharing a mutable renderer would change process isolation and require explicit document ownership across all callbacks.
- Subdividing the existing private backing preserves virtual layout and offers an independent way to reduce RAM charges.

### What worked

- The existing Monitor TypeScript parser loaded directly in Node. The five GENODE-035 UI rows sum to 712.2109375 MiB and 719 used capabilities.
- The upload returned `OK: uploaded GENODE-041 Renderer sharing and selective presentation.pdf -> /ai/2026/12/18/GENODE-041`.

### What didn't work

- The historical GENODE-015 experiment only supported a reduced write count. Its timings did not establish a latency improvement.

### What I learned

- The old row helper compares against an existing source buffer. The Studio client must provide one at a cost of 2,457,600 bytes per surface.

### What was tricky to build

- The 512 MiB pool can need 1,024 backing caps at 512 KiB granularity. The proposed smaller deployment quota of 1,600 would leave about 950 after bootstrap. Coordinated retaining 2,048 with the deployment owner.

### What warrants a second pair of eyes

- Review release of partially occupied chunks and the first-frame invalidate rule.

### What should be done in the future

- Exercise sparse and dense cases and measure real per-process guest RAM and caps, including any workload changes.

### Code review instructions

- Start with the guide's memory and presentation diagrams. Compare them with `blink/pool/pool.cc`, `blink/src/app/blink_window/main.cc` and GENODE-014's `scripts/damage.h`.

### Technical details

- The probe used `children(readFileSync(path,"utf8")).filter(x=>x.name.endsWith("_ui"))` on GENODE-035's `sources/boot-initial.txt`.
- GENODE-015's `sources/06-pixels/diary.txt` reports 45,809,664 full and 20,160,512 selective writes in bytes, twelve presentations per mode.

## Step 2: Build a smaller private pool and measure selective row copies

After all six guide uploads completed, I changed the native window and the pool's allocation unit. The renderer and its ABI stay unchanged. I kept the same source implementation for both pool policies and selected the smaller backing size with a Genode per-object target flag. The resulting executable can now collect evidence directly from each Studio client.

### Prompt Context

**User prompt** — See Step 1, especially the request for implementation after delivery and a detailed diary.

**Assistant interpretation** — Preserve separate applications while changing how much memory a window backs and how many rows it publishes.

**Inferred user intent** — Reduce the cost of a real desktop with several Blink applications and quantify the tradeoffs.

**Commit (code)** — Genode source 6aece81. Design and delivery 78326fa.

### What I did

- Verified `CC_OPT_$(subst .,_,$*)` in Genode's global make rules and examples in the Records target. Used `CC_OPT_pool` only in `blink_window`.
- Updated the backing table index, offset, allocation and empty-chunk release scan as one change. Kept whole-superpage zero semantics, page-sized attachments and the existing quota transfer.
- Logged the number of actual backing chunks and occupied superpages at frame 1 and frame 12. Count under the allocator mutex and print after releasing it.
- Added a bounded row comparison based on GENODE-014's helper and a private Genode RAM dataspace for the Studio role. Used one existing framebuffer mapping throughout. The window logs the first twelve presentations per process to match GENODE-015's sample count and then stops making measurement calls.
- Relinked with the existing GENODE-023 script in tmux. Supplied the binary digest to the guest builder.
- Compiled the production helper against host vectors. Probed Linux mmap with a one-page C++ program and used that operation for writable test memory in a fixture compiling the actual pool implementation against simulated Genode interfaces.

### Why

- A regular 4 KiB page in a formerly empty superpage can force 2 MiB of backing. The new window policy commits only 512 KiB of backing in that case.
- A destination used for comparison must represent the last publication. A second call to obtain a framebuffer dataspace would replace its mapping, as GENODE-015 discovered. The new code allocates private scratch memory instead.

### What worked

- The second build compiled main.o and pool.o and linked blink_window. The deployed digest starts with `c674ec5e0a17`. The allocation instruction used `0x80000`, equal to 524,288.
- `scripts/check.sh` passed the default and window pool tests, including rollback of failed allocation and attachment with an existing neighboring page, in-chunk offsets and the final page. The row tests passed invalidation, unchanged output, edge changes, padded source stride and dense updates.

### What didn't work

- The first native compile stopped at `input_session/client.h:29:34: error: reference to ‘Local’ is ambiguous`. Introducing a top-level Local namespace from a header before the GUI includes conflicted with Genode::Local. I gave the helper a distinct Blink_window namespace and repeated the build.
- The dense host case cost 140,479 ns on average against 131,143 ns for unconditional memcpy. The extra comparison has a cost even when it finds an early difference in each row.

### What I learned

- Across twelve one-row samples the helper wrote 38,400 bytes compared with 29,491,200 bytes for unconditional host copies. This host experiment compares two ways to publish an existing image. The previous Studio client rasterized directly into its GUI buffer. Neither host timing includes Blink.

### What was tricky to build

- Simulating an allocation failure halfway through enable must preserve all earlier mappings and the original page ownership bits. The test crosses a chunk with one already present page, one newly attached page and one denied page.
- The fixture records attachments and validates offsets and capability lifetime. It does not simulate page faults, permissions, service quota transfers or concurrent scheduling.

### What warrants a second pair of eyes

- A first-frame report may sample a smaller heap than a later active session. Compare the same client name and workload wherever possible and report additional processes separately.

### What should be done in the future

- Collect guest serial records, child reports and screenshots from the integrated image. Separate copied rows from refreshed area and modeled write coverage from actual raster operations.

### Code review instructions

- Run `bash /absolute/path/to/GENODE-041--renderer-sharing-and-selective-presentation/scripts/check.sh` from the Genode source checkout. Inspect `sources/host.txt` for the recorded single run.
- Review `git show 6aece81` starting with the change to `free_unused` and finishing with `paint`.

### Technical details

- Host fixture used g++ with C++20 and -O2. The two validators compile the same pool.cc with and without BLINK_WINDOW_POOL. The Linux virtual interval is anonymous and only pages touched by bzero need writable backing.
- The twelve paired display samples alternate order. Frame dimensions are 800 by 768, with 3,200 bytes in a packed row. The host tests compare all destination bytes after every presentation.
