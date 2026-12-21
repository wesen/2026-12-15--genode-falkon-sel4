---
Title: Investigation diary
Ticket: GENODE-061
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Investigation record for the Tasks view measurements, evidence, review and publication."
LastUpdated: 2026-12-20T14:20:10.788015561-05:00
WhatFor: "Recover experimental decisions and reproduce the guest trials."
WhenToUse: "When reviewing the results or replaying a guest."
---

# Investigation diary

## Step 1: Establish a baseline for one visible UI process

I checked the merged Atlas desktop before estimating another allocator saving. The Fleet policy already selects worker_libc.lib.so for the graphical child. GENODE-060 also changed other memory flags, so I separated that comparison from the new workload.

### Prompt Context

**User prompt (verbatim)**

> ok, Let's create a new docmgr ticket and study this in depth, so we can figure out ideally how to reduce this to like 10 MB or whatever. Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Save every script and such in the ticket. commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Assistant interpretation** — Investigate the cost of one live Blink view and give a new engineer a reproducible path toward the requested size.

**Inferred user intent** — Distinguish costs that scale with the app from costs imposed by each process. Keep measurements and decisions recoverable.

**Commit (code)** — `ec01557` records scope and the image survey.

### What I did

- Created GENODE-061, a guide and diary with docmgr. Read policy.js, blink_window/main.cc, Studio and the GENODE-060 memory experiment.
- Probed KVM, the Fleet lock, debugfs at the partition offset, esbuild 0.25.12 and a one-pixel PIL image. The index file was 356589 bytes.

### Why

- Interpret 10 MB as a rounded target of 10 MiB charged by the nested init to tasks_ui. Record the worker independently.

### What worked

- The lock was available, KVM accessible and the image readable. The filesystem had 143 GiB free.

### What didn't work

- The previous description of slab as a possible next step was stale. The merged source already routes the library.

### What I learned

- The memory build records PA and code at specific points. Heap and capacity probes are separate compile-time options.

### What was tricky to build

- Read the section sizes from the deployed executable because the build and the retained desktop could have diverged.

### What warrants a second pair of eyes

- Check which policy and library shipped with the image. Keep loaded code separate from writable segment extents.

### What should be done in the future

- Run the unchanged Tasks service with progressively less UI work in fresh disposable guests.

### Code review instructions

- Start at scripts/00-image.sh and the four reports in GENODE-060/sources/memory. Confirm the boot image remains read-only.

### Technical details

- Genode e9d3b36147b8a225de9b015bdb1a540d7165bd02, lab 8556187. The probe used sgdisk -i 3 and debugfs -R stat. No host environment dump.

## Step 2: Validate the comparison with a real Tasks update

I ran two pilots to verify the read path, visibility and operator request. One small document displayed First light on a 952 by 1023 tile, although the serial trace included a refused call. I fixed the startup overlap before collecting the series. The full client painted the stored row in the same layout.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Test a way to reduce private UI memory without changing how tasks are persisted.

**Inferred user intent** — Identify whether a 10 MiB goal should drive a new view, a new client or a deeper change.

**Commit (code)** — `ec01557` contains the initial survey and runner. `d9411ef` adds the corrected probe and collection checks.

### What I did

- Used the retained mem62.img, the GENODE-010 boot driver and parser, GENODE-006 HMP driver and Studio deploy.py. Built the diagnostic document with the existing esbuild binary. A replaces nothing, B replaces only the view function, C and D replace the client document.

### Why

- An empty web page without a real worker would miss the cost of the state bridge. An entirely different binary would change both the loader and the renderer.

### What worked

- C8 and A0 returned value 1 for call tasks add. The former showed First light. The retained image SHA-256 begins 81184f93. PIL identified the complete interior changing color in C1.

### What didn't work

- `python3 -B 02-run.py C0 A0` stopped with `the volume is not clean`. Repeating as C9 with e2fsck diagnostics exposed `Unconnected directory inode 216 (was in /depot/lab/raw/fleet)`. Skipping mkdir for existing directories on the private copy passed all five checks.
- `python3 -B 02-run.py C8 A0` showed `Error: notebook request refused` in C8. Both an eager read and Watch requested the first state. Removed the eager call. All pilots are excluded.

### What I learned

- Channel::Watch immediately arms with a dash and later re-arms before notification. Channel::Client::send rejects an overlapping request. Controlled single writes avoid ambiguous generations.

### What was tricky to build

- The old script chooses the destination by its own path. I relocated it in a temporary directory, removed its directory creation loop and kept readback, cmp and e2fsck. No other ticket changed.

### What warrants a second pair of eyes

- Verify that the unchanged package in C/D still supplies view and style strings. No conclusion about a specific JS library follows from replacing the whole client.

### What should be done in the future

- Finish the reverse-order repeat. Test retained geometry separately using the zoom command in commands.ts.

### Code review instructions

- Inspect the read handler in scripts/01-document.ts, the temporary image transform and finally block in scripts/02-run.py, then region and serial filters in scripts/03-evidence.py.

### Technical details

- The pilot and main sequence run separately in tmux. Each boot takes the Fleet lock, uses two vCPUs and 12288 MiB memfd RAM on KVM, then releases a temporary qcow2. A 12 s pause matches GENODE-060. Only diagnostic code uses a bare DOM to remove Studio from the comparison.

## Step 3: Separate client cost, first-paint backing and retained geometry

All ten measured boots finished. The unchanged client used 39.850 MiB after an addition on average. Replacing the entire client with a title-only document cut 17.814 MiB, whereas replacing just the view function saved 0.529 MiB. Even the color control used 21.293 MiB.

Zooming supplied a second test of the accounting model. After restoring the original geometry both PD charges stayed elevated and each PD's limit remained 4,014,248 bytes lower. This is exactly the difference in unrounded four-byte framebuffer payloads.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Determine how far the measured reductions go and distinguish what is observed from what remains speculative.

**Inferred user intent** — Give an engineer enough evidence to reject attractive changes that cannot deliver a 10 MiB view by themselves.

**Commit (code)** — `d9411ef` recorded the client controls. `8530f67` records the completed series, zoom evidence and budget calculator.

### What I did

- Ran `02-run.py D1 C1 B1 A1 A2 B2 C2 D2`, then `02-run.py --zoom A3 D3` via tmux. Collected the ten tags in order with `03-evidence.py`. Inspected A1 after and the pilot title. Ran `04-budget.py` against reports, ELF records and the older data.
- Retained original frames for A1 through D1 and A3 plus the client-area difference bounds for every pair. Recorded the credit change and the charge independently.

### Why

- The paired order checks sensitivity to position. The zoom trials have a different protocol and do not contribute to the two-run means.

### What worked

- The same worker ID and UI ID persisted throughout each trial. All added rows changed pixels inside the client. Eight primary measurements and both geometry cases passed. Four views in the older m62 reports summed to 164.203 and 168.266 MiB.

### What didn't work

- Running `python3 -B "$s61/04-budget.py"` against the first five partial captures produced `AssertionError` at the order check as intended. Re-exported all ten after both series exited. Some runtime traces still report libc warnings. Their presence does not identify an allocation leak.

### What I learned

- The cluster of 21–22 MiB persists without the ordinary Studio client. Seven writable extents plus the normal raster explain about 9.36 MiB under the current loader model. The remaining attribution requires a synchronized measurement.

### What was tricky to build

- In A3 the net change of 2,666,496 bytes was smaller than the predicted raster growth of 4,014,080. D3 grew 4,030,464 bytes. A quota decrease is separate from these net increases. The trace has no allocator counters at the restoration checkpoint.

### What warrants a second pair of eyes

- Review `sources/budget.txt` and the four A3 screenshots against `Window::resize` and `Gui::Connection::buffer`. C and D disable production functionality. Two starts per primary case and one zoom per extreme support diagnostic comparisons only.

### What should be done in the future

- Measure actual grant lifetimes and correlate with JS heap and PA counters in the same epoch before assigning the residual. Test shrinking only the private raster with the framebuffer stride preserved.

### Code review instructions

- Run `python3 -B scripts/04-budget.py` from the ticket and compare stdout with sources/budget.txt. Follow A1 in trials.json. Look for the worker response and the changed heading in screenshots/A1-after.png.

### Technical details

- All guest processes exited, the shared lock was free, and the disposable volumes and overlays were removed automatically. The directory sources/local used 1.5 MiB and the host still reported 143 GiB free. The user’s retained image, disks, Genode source and separate UI work were unchanged.

## Step 4: Review the engineering guide and deliver the PDF

The target applies to a live independent graphical PD. Even after removing most of the UI, the most austere control still exceeded it by 11.293 MiB. I explained which changes could reduce a fresh view, recover retained memory, or change the cost of an additional view. They are three different questions.

I reviewed the draft against the loader, GUI session interface, damage comparison and instrumentation. The final guide records the bound of the current evidence and gives the next engineer a sequence of experiments, source references and acceptance checks.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Provide a self-contained guide, an evidence trail and the requested reMarkable copy.

**Inferred user intent** — Allow a new engineer to repeat the calculation offline and understand the cost of moving away from isolated windows.

**Commit (code)** — `8530f67` contains the guest records and budget script. `e489454` records the guide, review and delivery.

### What I did

- Wrote the first draft in the design document, kept a local review copy and separate notes in sources/local, checked the full draft and revised the accounting explanation, source map and implementation plan. Linked seven files with docmgr.
- Recomputed the offline budget and compared it byte-for-byte with the committed text. Verified all primary means, worker charge, retained images, and the two geometry deltas.

### Why

- Growth of one local raster and an upgrade to a GUI session change different fields. The guide must prevent those from being conflated. A future intern also needs the exact pitch used by each row.

### What worked

- `docmgr doctor --ticket GENODE-061 --stale-after 30` reported `All checks passed`. The upload command returned `OK: uploaded GENODE-061 - A 10 MiB Blink window.pdf -> /ai/2026/12/20/GENODE-061`.

### What didn't work

- The original image lacks the synchronized late probes needed to name the residual. The first draft also treated changed rows and the span of the refresh as equivalent. I corrected that distinction by checking `Window::paint` and `damage.h`.

### What I learned

- The existing `presented` counter stops incrementing after twelve samples. Future diagnostics need an independent frame sequence. In the proposed shrink path the second row begins at 3,808 bytes for compact source pixels and at 7,672 bytes for the retained destination.

### What was tricky to build

- Retaining a simple view still pays for the bridge and script runtime. The A-to-C difference therefore describes the complete document change without assigning all 17.814 MiB to a framework.

### What warrants a second pair of eyes

- Read Sections 4 and 5 together. The seven writable segments are a loader estimate. A quota donation and net PD charge are separately observed. The 10 MiB result for a hypothetical second shared view remains untested.

### What should be done in the future

- Instrument the slab backing path and the same presentation checkpoint. Test two independent pitches on exactly the zoom transition above. Record functional checks before considering a shared renderer.

### Code review instructions

- Start with the offline command in Section 7. Inspect raw snapshots and original frames. Read the staged implementation plan and its risks before editing anything in Genode.

### Technical details

- The upload used `remarquee upload bundle <guide> --name "GENODE-061 - A 10 MiB Blink window" --remote-dir "/ai/2026/12/20/GENODE-061" --toc-depth 2 --non-interactive`. Guide SHA-256 is `40bac1047c7f3d219af73a4ad8c4c5b8b99f00b9228712f54b2fcfdbd7e39a86`. Evidence is the uploader acknowledgement. No independent device sync check.

## Step 5: Separate the cost of markup, style rules and the required script context

The follow-up questions added two hypotheses to the completed study. I reopened GENODE-061 to keep the scripts and results with their baseline. The first experiment asked whether an otherwise empty HTML document would run without JavaScript. The second asked how the same raster behaves when its document and stylesheet increase in size.

The true script-free case failed in InstallPage. I preserved the failed input and both startup attempts, then added only a constant expression to all successful fixtures. The 1,024-cell case grew by 8.121 MiB relative to one cell. The final 1,024 CSS rules added another 1.242 MiB without changing the sampled image.

### Prompt Context

**User prompts (verbatim)**

> did you also try with like, bare html, increasing amounts of css and html? can a single UI process btw do multiple "windows"?

> ok, also benchmark memory growth when doing multiple views.

**Assistant interpretation** — Run a document complexity experiment and a separate view-count experiment.

**Inferred user intent** — Distinguish the cost of changing a document from the cost of opening another view or starting another renderer.

**Commit (code)** — `f1b17e0` closed the original scope. The next commit adds the static workload and Atlas test fixtures.

### What I did

- Reused the ticket runner for fixed geometry and fresh overlays. Added scripts/documents.py and scripts/06-static.py. Captured raw reports, HTML digests, first-paint counters and client image digests in sources/static.json.
- Inspected Gui::Top_level_view, the wm session list, Desktop::present and the shell components report. Built a TypeScript diagnostic scene using the existing esbuild pipeline.

### Why

- The initial 21.29 MiB probe also listened for state changes. A blank control and explicit CSS changes check whether that bridge work accounted for the high starting charge.

### What worked

- Seven successful layouts reached 952 by 1023 and were sampled after 12 seconds. The 32 and 1,024 rule cases had the same client-region digest as the unmodified grid. No scripted mutation was necessary.

### What didn't work

- `python3 -B -u scripts/02-run.py --static empty` initially reached `Blink document did not create a script context`, `Error: local document: renderer startup` and then `RuntimeError: Sempty: tile, exit=None`. Fleet attempted startup twice. `06-static.py` initially expected only one pair of error records and stopped at `assert len(errors) == 2`. Updated it to verify every pair.

### What I learned

- The native entry requires a main-world API. `<script>0</script>` was sufficient. The empty document's 21.293 MiB agrees with the state-driven color probe. A small markup payload can still create many layout and paint objects.

### What was tricky to build

- The grid must fit entirely in the tile while the geometry, row count and final colors stay fixed for CSS comparisons. The common rules cover 32 cells per row with a 28 px square in a fixed 896 px body.

### What warrants a second pair of eyes

- The visible content is deliberately repetitive. A 1,024-cell run is one sample and not a general bytes-per-node coefficient. The screenshot digest is for the interior excluding dividers.

### What should be done in the future

- Separate same-document GUI views from independent workers and independent renderer PDs. Keep the full-screen Atlas charge visible even when its additional cost is small.

### Code review instructions

- Compare scripts/documents.py with the inputs in sources/static.json and review the failed startup in blink/renderer/document.cc::InstallPage. Read the layout checks in scripts/06-static.py.

### Technical details

- Order was empty, plain, one, row, grid, rules32, rules1024. The first blank has a short script for context creation only. The shared test uses Desktop::present's ID-zero chrome views. The renderer's singleton app pointer and EmptyLocalFrameClient::CreateFrame returning null preclude a claim of independent embedded pages.

## Step 6: Measure actual Genode views and independently rendered windows

The same six Field notes cards appeared in three different arrangements. Full-screen pixel digests matched at each growth step. With the flat and layered versions the Atlas PD held 30.969 MiB at six. With separate processes the shell and six Blink children held 155.031 MiB. Six ordinary Tasks windows in the same test shell raised the corresponding UI sum to 256.496 MiB.

I kept workers separate in the results. The shared cards contain repeated static content. They provide no isolation from other cards and have no per-card worker binding. The measured advantage therefore applies to this way of drawing trusted panels. It does not establish a cost for multiple independent Blink documents or separate V8 isolates in a single PD.

### Prompt Context

**User prompts** — See Step 5.

**Assistant interpretation** — Quantify the incremental RAM cost of a real view in one process and compare it with isolated windows.

**Inferred user intent** — See whether the 10 MiB goal is more tractable per additional panel than per initial renderer.

**Commit (code)** — `0e34930` includes the scene and document generators. The following commit preserves the results, replay tools and reviewed supplement.

### What I did

- Used the Atlas shell’s existing GUI and inspection API. Booted shared1, split1, flat1 and studio1 sequentially on fresh overlays in tmux. Held each layout for twelve seconds, inspected the raw records, verified all six Studio generation-zero callbacks and inspected the six-window screen.
- Collected samples with `07-collect.py` and reproduced the published tables with `08-growth.py`. The primary `04-budget.py` still reproduces its original text.

### Why

- The flat control separates adding a DOM subtree from registering another Genode view. The external card path is a pixel-matched comparison with an actual independent renderer. Stock Tasks gives a practical point of reference.

### What worked

- Every requested native layer count appeared in a presented frame. RGB digests matched across shared, flat and split at the same counts. All six independent card renderers used 20.90625 MiB each. The worker aggregate in both external tests was 34.523 MiB. The first-to-sixth UI slopes were 0.7539 MiB for shared, 21.6867 for split and 38.5195 for Studio.

### What didn't work

- The check `ar t "$l55/libdocument.a"` could not open the cleaned object members of a retained thin archive. This did not prevent measuring multiple real native views through `Desktop::present` in the deployed renderer.
- Closing all extra views restored the original empty image but the shell was still at 30.973 MiB and 131 caps after 12 seconds. The same held for the flat control.

### What I learned

- The existing desktop can already display several real Genode view rectangles from one Blink canvas. It allocates a separate base view. Each additional layer can refer to the same source pixels, while the native component and application-specific state remain distinct questions.

### What was tricky to build

- The outer shell reports sometimes reflected the prior scene at first. Kept the full list of received RAM reports for each stage and used the last one. The nested reports use each child’s epoch and ID, and the screen digest covers the whole display.

### What warrants a second pair of eyes

- The two accounts in UI totals cover the shell plus the external windows only. The analytical comparison excludes GUI servers and may also hide resource donations. Shell growth includes reporting overhead. There is one growth pass per configuration.

### What should be done in the future

- Compare repeated close and reopen cycles and the same independent workers attached to a trusted shared client. Measure input latency and compositor work before choosing a production layout.

### Code review instructions

- Read the second design document and `scripts/05-atlas.ts`, inspect the four files ending in `-4.png` for six visible items, and run `python3 -B scripts/08-growth.py | cmp - sources/growth.txt`. The supplement describes the actual graph and support boundaries.

### Technical details

- The first draft and private revision notes are in ignored sources/local. Seven file relations were added. `remarquee upload bundle` acknowledged `OK: uploaded GENODE-061 - HTML CSS and multiple views.pdf -> /ai/2026/12/20/GENODE-061`. Markdown SHA-256 is `d44f55ad51b268da63cf9795ea3f2f0d80809b0f11b82beba14d4c207d374dcb`. All test guests exited. The Fleet lock was available, no disposable disks remained, and 143 GiB was free.

## Step 7: Reopen the study and build at the boundaries of the renderer

The earlier 21.29 MiB floor includes Blink, a main-world script context and the enlarged raster. It does not measure initial process creation. I reopened the ticket to find the first charge at each boundary and to try lower-cost configurations with a real display.

I kept the retained image and the developer checkout intact. The pinned detached worktree owns the build tree, the ticket owns scripts and serial evidence, and the existing distcc setup on uu handles cross-compilation.

### Prompt Context

**User prompts (verbatim)**

> so is there no way to reduce the initial ram allocations a new process does? wy is it so much?

> feel free to instrument blink itself if that provides betterinformation, btw.

**Assistant interpretation** — Measure the allocations that occur even without application behavior. Include stages inside Blink and test changes that could reduce the fixed costs.

**Inferred user intent** — Understand how far an independent renderer can move toward 10 MiB and which costs are specific to this implementation.

**Commit (code)** — This entry accompanies the isolated-build driver and experimental image harness. The previous comparison ended at `25097aa`.

### What I did

- Verified the local CPU affinity list 0–7, 143 GiB free, a writable KVM device outside the filesystem sandbox, a free Fleet lock, the existing staged compiler and 32 logical CPUs on uu. Reopened GENODE-061 with tasks kz9i and 7gdk. Created `scripts/09-build.sh` and extended `scripts/02-run.py` to record image substitutions with digests, including resource packs, renderer, slab library and font variants.

### Why

- The old archives are thin. Their members were reclaimed, so trying to inspect a retained archive alone returns “No such file or directory”. Rebuilding the same source in a private checkout permits real renderer changes while the launcher continues to use its established image.

### What worked

- After correcting the ticket path, GN generated 19,231 targets. The distcc smoke test printed `probe objects match`, and Ninja planned 21,193 steps including resources. The first two-font run passed file readback and e2fsck, started Tasks and reported 21,796 KiB used against 21,804 KiB in the earlier blank control.

### What didn't work

- The first attempt stopped at `realpath: .../../../../19/GENODE-060--*/scripts: No such file or directory`. The driver starts at the ticket root, one level above scripts. I changed it to `../../19` and confirmed that it resolved before starting again.

### What I learned

- The blank control still contains `<script>0</script>`. The production `InstallPage` requires an API binding, so an empty document without a script needs a distinct experiment. Missing fonts can also change pixel output. Compare pixels for controls with text.

### What was tricky to build

- The pack IDs depend on the build. Keep the binary and its resource files together. Multiple substitutions must be made on the disposable copy of the source partition. Reuse GENODE-060’s readback and e2fsck checks.

### What warrants a second pair of eyes

- Check `git worktree list`, the commit pin and the commands in the build driver. All work on the other machine uses the existing SSH distcc dispatch. No compiler cache was assumed.

### What should be done in the future

- Capture the libc entry, the Genode host and Blink stages. Test live application behavior as well as the empty case. Continue separating used RAM from quota transferred to the GUI service.

### Code review instructions

- Review the extended image harness and `09-build.sh`. Compare `sources/local/vera/Hempty/static.report` with `sources/static.json`. The new case removes Lato, DejaVu and Inter entries from the application VFS and leaves Vera Sans and Vera Mono.

### Technical details

- From the prepared tree, the tmux build runs `nice -n 5 taskset -c 0-4 bash $scripts/09-build.sh` with arguments `prepare`, `compile` and `link stock61` in order. The first QEMU series uses `python3 -B -u $scripts/02-run.py --series vera --vera --static empty plain grid`. The hashes, reports, serial and PNG are under the named series directory. The probe uses two vCPUs and the same 12,288 MiB memfd configuration as the earlier trials.

## Step 8: Trace libc startup, bound the font contribution and inspect relocations

I rebuilt Fleet's slab libc with phase counters. The first measurement comes from `Component::construct` before the libc kernel. The executable and dependent libraries are already mapped. This records the result of loading them separately from libc initialization.

I inspected the imports of the deployed binary and the exports of the deployed worker library. A symbol identifies a potential dependency. Only a trace confirms a particular call.

### Prompt Context

**User prompts (verbatim)**

> feel free to compile on uu.local with distcc or so, if you need to do significant amounts of c++ compile

> can we ditch libc?

> how hard is it to replace libc entirely and go straight against genode primitives?

See Step 7 for the initial task.

**Assistant interpretation** — Continue the remote build. Distinguish native allocation from replacing the C runtime and its dependencies.

**Inferred user intent** — Choose a small change with a measurable effect on the startup cost.

**Commit (code)** — This entry covers the allocator and ELF probes following `d31b6bb`.

### What I did

- Ran `scripts/10-libc.py` with a private copy of Fleet’s build rules. Instrumented component.cc, the slab allocator and malloc RAM wrapper, the managed mapping registry and pthreads. Used `--series entry --probe-libc --static empty plain grid`, `--series entryapp --probe-libc A1 D1` and the Vera series in Step 7. Collected the evidence with `scripts/12-samples.py --collect vera entry entryapp`.

### Why

- The PD used counter includes heap backing. Count new and freed dataspaces at the existing malloc owner separately from the live allocations. Record managed anonymous sizes at registry insertion and removal inside libc.

### What worked

- Five instrumented UI launches started at 6,582,272 B. After constructors they used 7,241,728 or 7,245,824 B. The three static controls matched the stock late reports and interior hashes. Removing seven optional fonts saved 8, 608 and 604 KiB for the empty page, plain text and grid with identical interior digests. Both interactive programs accepted an added task, returned 1 and changed pixels.

### What didn't work

- The default and project Python installations both returned `ModuleNotFoundError: No module named 'elftools'`. The existing readelf and nm tools expose all necessary fields. A multiplexed SSH connection occasionally reported `Session open refused by peer`. At 7,444 steps Ninja had recorded zero failed commands and the 32-slot build continued.

### What I learned

- Of 532 undefined dynamic names, 251 are exported by the shipped slab libc, including 42 pthread names. The port in `base/threading/platform_thread_linux_base.cc` requests 1,032,192 bytes, the maximum in Genode’s `pthread_attr_setstacksize`. Two such requests appeared in the empty case and four in Tasks. This is distinct from stack depth.

### What was tricky to build

- The counter named `objects` includes alignment and header room. The `chunks` counter also rounds small objects to slab classes. The `heap` counter is the backing for both. Thread_object requests exclude the component’s own entrypoint.

### What warrants a second pair of eyes

- Background threads can start between snapshots. Compare only the UI’s samples with its parent report. The worker and Atlas are distinct processes.

### What should be done in the future

- Test Chromium thread policy, the native V8 data route and read-only local pointers in a separate link.

### Code review instructions

- Run `bash scripts/11-elf.sh` and compare stdout with `sources/loader.txt`. Read `scripts/10-libc.py` and run `python3 -B scripts/12-samples.py entry entryapp vera` on the retained data.

### Technical details

- Of 723 interior .data.rel.ro pages, 176 intersect dynamic targets. The other 547 are candidates. `scripts/13-layout.sh` compiled two pointers with the cross-compiler. The (READONLY) output had flag A for the local pointer, while the external one retained WA. The probe does not establish how much will move in Blink.

## Step 9: Keep the rendering experiment separate and prepare the Blink probes

I pushed the completed lab work, confirmed the exact Genode merge commit on the fork, and updated the lab’s detached submodule to the revision under test. The launcher still points at the baseline. The reduced-raster work is on a separate branch.

The expensive alternative to a full private raster is direct painting into the server’s buffer. Our earlier direct variant republished every row. The new implementation keeps the same byte comparisons, with a scratch buffer that can be shorter than one window.

### Prompt Context

**User prompt (verbatim)**

> push to my wesen fork, btw...

See Steps 7 and 8 for the instrumentation and compilation requests.

**Assistant interpretation** — Publish the lab scripts and the experimental renderer, preserving an independently bootable control.

**Inferred user intent** — Make the prototype inspectable and reproducible as the measurements progress.

**Commit (code)** — `a05336b` in the lab pins `e9d3b36147`. The first raster commit on `wesen/genode-sculpt:genode-061-startup` is `e3d0b2ca8363ce02f0e841a9d193e8e083b065c7`. This entry accompanies the lab harness for the fork.

### What I did

- Fast-forwarded wesen/2026-12-15--genode-falkon-sel4 from fa38d46 to 3f800d9 and then a05336b. Fetched the clean detached submodule and verified ancestry before switching it. Created the dedicated b61-render worktree for the new branch. Committed the raster source, exported `scripts/bands.patch` and verified the remote branch with git ls-remote.

### Why

- This separates the control and experimental sources. One paint record can be replayed over shorter Skia surfaces. Blink receives one animation and lifecycle update per frame. Each callback compares only the rows produced and merges their damage bounds. Atlas supplies the full surface and no callback.

### What worked

- The host C++ test reported `7232 row coverage and pixel comparisons passed`. It exhausts all dirty-row masks through eight rows, covers invalidation, padding, real window dimensions and a partial last band. The HID parser accepted a top-level raster_rows attribute. The Chromium thread translation unit compiled with GetDefaultThreadStackSize returning zero, leaving the default selection to libc.

### What didn't work

- Three early attempts to compile the document outside the build graph lacked generated headers, successively `debug_annotation.pbzero.h`, `browser_interface_broker.mojom.h` and `v8_cache_options.mojom-forward.h`. Wait for the document input dependencies. The distributed compile of state_cookie.o returned `unexpected eof on fd7` once. Ninja continued independent units. The failed edge must be rerun before linking.

### What I learned

- The renderer’s script guard and per-application heap checks sit above the actual creation of the isolate. I added cuts in Chromium’s blink_initializer.cc and v8_initializer.cc, including core registration and V8PerIsolateData initialization. `ninja -t commands -s` reported the three requested single-edge compile commands on the installed Ninja. This avoids extracting the entire dependency closure.

### What was tricky to build

- A band can have a shortened final height. Pixel addressing in the destination must use the retained GUI stride. Coarse-grained timing around the whole draw would mislabel row comparison as painting, so the callback accounts for its timed portion separately.

### What warrants a second pair of eyes

- Check capture semantics for rows that cross glyphs, filters or shadows, and use the same model response for comparisons. The host test exercises copy and coverage only. It does not prove identical Skia playback.

### What should be done in the future

- Link the original compiler output first. Exercise the diagnostic and reduced builds under KVM. Compare late RAM to the independent parent report, image hashes and request behavior. Check failures for renderer restarts.

### Code review instructions

- From the pinned checkout, inspect the patch with `git apply --check --unidiff-zero "$scripts/bands.patch"`. Run `g++ -std=c++17 -Wall -Wextra -Werror -O2 -I "$experiment/repos/gems/experiments/blink/src/app/blink_window" "$scripts/15-damage.cc" -o "$local/damage-test"` and execute it.

### Technical details

- `scripts/14-variant.py` reuses the actual GN compiler arguments, prior owner and data experiments, and the Genode build rules. The diagnostic source edits are in `scripts/phases.py` and `scripts/phase61.h`. The default runtime height is the entire raster. No startup saving is inferred from the host-only tests.

## Step 10: Run a real native component in the Tasks slot and suspend the local build

The user asked for a parallel study of how to remove libc one dependency at a time. GENODE-062 supplies both the dependency audit and a small native program. I ran the program in a private Fleet disk. This gives us an empirical lower-level control for the startup comparison.

I paused local compilation at the user's request. The scheduler and its local compiler children are stopped. The reusable worktree and build log must remain until this experiment resumes or the user decides to discard it.

### Prompt Context

**User prompts (verbatim)**

> Can you run a subagent that works out how to get rid of libc and go straight to genode primitives for blink? Create a new docmgr ticket, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.

> ok, and tell it we can obv do it incrementally / dependency per dependency.

> pause the compilation on th elocal machine for a bit.

**Assistant interpretation** — Delegate the companion report and collaborate on a measured baseline. Pause compilation without losing completed work, while the report proceeds.

**Inferred user intent** — Decide on a sequence of implementable steps using measurements from the guest instead of assuming the whole operating system has to be replaced.

**Commit (code)** — This checkpoint follows `0c00c55` in the lab. The Genode experiment remains on the separate fork branch.

### What I did

- Assigned GENODE-062 to the requested parallel agent. Added `--native-control` to the existing KVM harness. Confirmed the control’s only DT_NEEDED is ld.lib.so and verified SHA-256 `25318a97a5cef92c9be8a5337eb390ecf274667eddc04a7fe3f45693242a4a67`. Added a separate Fleet ROM and selected it in the UI only. The agent preserved the serial markers, parent report and file hashes under GENODE-062/sources.

### Why

- Changing the shared blink_window binary would also replace the Atlas shell. The package-specific ROM and the manager substitution keep Atlas alive and retain the worker and its normal routes. The base-only component has no GUI and executes no application JavaScript.

### What worked

- The native component reported 421,888 bytes at entry, after static constructors, after the ROM attachments and at the Timer callback. The corresponding capabilities were 13, 13, 17 and 16. The parent confirmed 412 KiB and 16 caps after twelve seconds. The UI process could map 11,325,440 bytes of packaged resources within that charge. No assumption about the backing cost to the ROM server follows from this.

### What didn't work

- Seven distcc commands failed after transport interruptions. One diagnostic compilation rejected the first hunk of `gin.patch` with `Hunk #1 FAILED at 15.`. Each old context line matched. The same patch applied with git apply in an isolated copy, yielding exactly the declaration and the allocation call. I updated the driver and left compilation for the next authorized run. An earlier edit to the layout script had an unmatched quote, caught by bash -n and fixed before use.

### What I learned

- The existing 32 distributed jobs had picked one of four SSH masters by PID remainder. The log contained bursts of `Session open refused by peer`. I checked that a descriptor-based flock held and released across child commands, then installed a 32-slot local wrapper which holds one lock during each ssh command. The active build recorded no further failed commands between step 16,485 and suspension. This observation alone cannot establish the exact cause of the earlier failures.

### What was tricky to build

- The renderer, Blink controller, V8 initializer and PartitionAlloc request probes compiled after the Torque and Mojo generator actions ran. The V8 data branch still needs an object and a guest test. The unrelated NSS dependency is a specific link candidate from the companion audit. The layout driver now reproduces the previous linker script, SHA-256 `9d0bf47c85ceb2f50effbd29b7412c0548a74ac23873ec58e8dce5b2e577ed0f`, from tracked sources. I verified it twice.

### What warrants a second pair of eyes

- The pause targeted only descendants of the tmux build pane. At 19,432 of 21,193 reported steps, scheduler 1763402, eight compiler drivers and eight cc1plus instances all reported state T. No active QEMU remained. Do not start another Ninja on this tree concurrently. A rerun is expected to be necessary for the failed remote edges.

### What should be done in the future

- Once local compilation can resume, inspect the session, continue the existing job, rerun the failed graph edges, link stock61 and test the variants. Keep compile success, successful launch and identical rendered output as separate checks.

### Code review instructions

- Inspect `scripts/02-run.py` and the native62 binary selection. Run `python3 -B "$S/16-ledger.py" | cmp - "$S/../sources/startup/entry.txt"` and the replay in GENODE-062. The original multi-view analysis still returns the byte-identical growth.txt. The scripts now accept additional series for later comparisons.

### Technical details

- From the source checkout, `python3 -B "$S/18-local-build.py" status gen61-build2` reports the local state without modifying it. The script matches the exact output tree and session ancestry. The control command was `python3 -B -u "$S/02-run.py" --series nativea --native-control "$S/../sources/local/native62" A1`. The temporary image passed cmp and e2fsck before launch and the temporary directory closed after QEMU exited.

## Step 11: Compare writable ELF segments at entry and deliver the startup study

The earlier survey counted seven writable segments before a native control existed. Running that control exposed a much stronger test. The same Tasks package entered a different program under Fleet and gave us two concrete guest PD measurements to compare. The analysis in this step reads the existing measurements and ELF headers. There was no further compilation or guest launch.

The finding concerns the very first reading. The difference in page-rounded writable spans equals 95.74% of the difference in those readings. Once the real UI starts, almost all of the remaining allocation work is still ahead of it. The supplement separates what we know at entry from what needs a completed renderer build.

### Prompt Context

**User prompts** — See Steps 7 through 10 for the startup question, permission to instrument Blink, request for an incremental native design, fork destination and request to pause the local build.

**Assistant interpretation** — Use the native control to check the earlier writable-segment estimate. Continue the guide and publication work while keeping the suspended processes in place.

**Inferred user intent** — Identify which part of an apparently large UI process is already present when its first application code can measure memory. Avoid charging everything to one library.

**Commit (code)** — `f2570d798aaab73405d702bb3ae654cd8b2ce89b` — GENODE-061 reconcile native and Blink entry charges with the deployed writable segments. The harness is in `62703d6` and the native control and dependency inventory are in `9836937`.

### What I did

- Read the headers and SHA-256 of the actual diagnostic libc. Added `scripts/19-entry.py` and `sources/startup/{probe-libc,difference}.txt`. The script compares the package metadata across trials and verifies the image and module identities against the GENODE-062 inventory. It checks that the diagnostic libc requires the same libraries as the original. The two numbers used for the estimate are 5,910,528 and 12,288 bytes.

### Why

- The program installed for the `entryapp` trial had a diagnostic library. The original survey described the unmodified library. Assuming their memory layouts were equal would weaken the comparison. Leaving ld.lib.so out of both sums avoids assigning a fixed cost to the loader itself.

### What worked

- The new library’s writable length changed from `0x5d2a8` to `0x5d408`. Both round to 376 KiB. The observed difference at entry was 6,160,384 bytes, with 5,898,240 bytes of additional writable extent. The entry, growth and new difference replays regenerated their checked-in outputs byte for byte. The text control confirmed the 608 KiB and 604 KiB font results alongside the 8 KiB empty result. The original and diagnostic UIs displayed matching interiors.

### What didn't work

- No guest results exist yet for the proposed thread, read-only section, NSS or bounded raster changes. Compilation remains suspended. The last reported action is `[19432/21193]` with seven earlier failed edges. The staging tree and diagnostic outputs remain on disk for linkage after authorization to resume.

### What I learned

- The remaining 262,144 bytes happen to be equal to the libc component’s default stack request. `repos/base/src/lib/ldso/main.cc` applies that request to an already existing thread. `Stack::size` in `repos/base/src/lib/base/thread.cc` allocates a page-rounded deficit. Assigning all 256 KiB to the thread on the basis of the equal numbers would be unjustified.

### What was tricky to build

- The native and Blink trials share the package and provide the same ROMs, yet one has no framebuffer or JavaScript. The meaningful comparison is the first reading against the corresponding loadable segments. Comparing native at entry to Tasks after display would mix the entire cost of running the application into the estimate.

### What warrants a second pair of eyes

- Check the distinction between the seven non-loader objects and the eight-object closure. Look at the actual headers from the changed libc and the native ELF. The 95.74% figure describes the difference at entry only. The control also has a writable segment. The host test of 7,232 cases covers copying and damage accumulation, while rendering through Skia in the guest is pending.

### What should be done in the future

- Finish and retry the existing build after the user requests it. Confirm the rebuilt baseline and its matching packs before reading any variant results. Then test the no-NSS link as a single change and compare the startup reports, worker reply, interior hashes and late charges. The two implementation tasks in this ticket remain open.

### Code review instructions

- Read the third design document and compare its tables with `sources/startup/difference.txt` and `entry.txt`. From the source checkout, run `python3 -B "$S/19-entry.py" | cmp - "$S/../sources/startup/difference.txt"` and `python3 -B "$S/12-samples.py" entry entryapp vera`. The evidence check needs the adjacent GENODE-062 directory. The linked files and Markdown fences passed inspection. `docmgr doctor --ticket GENODE-061 --stale-after 30` reported all checks passed.

### Technical details

- The first complete draft and review notes stayed under ignored `sources/local` during the review. The revision moves the scope of the comparison to the beginning, explains the shared loader and separates the pending probes from measured guest results. `remarquee upload bundle` returned `OK: uploaded GENODE-061 - Blink startup and the native control.pdf -> /ai/2026/12/20/GENODE-061`. The remote main on the wesen lab repository matched the comparison commit after the push.

## Step 12: Resume distributed compilation and try resource packs without file descriptors

The user cleared the local pause. I resumed the suspended process group and continued the same incremental build. I verified the scheduler’s affinity and then checked the small V8 page allocator change separately. A second experiment replaces the two Chromium resource file readers without changing how the application reads HTML, uses fonts or initializes ICU.

The experiment is an implementation of the first resource step in the new GENODE-062 guide. It can isolate dependency removal from memory reduction. A shared mmap already reaches a VFS dataspace in this guest. A direct ROM attachment removes the descriptor and its extra open handle. Whether that saves any private RAM needs a controlled run.

### Prompt Context

**Question posed during the pause** — When should I resume local compilation? The build is suspended, and the guide can proceed without it.

**User prompt (verbatim)**

> you good now

**Assistant interpretation** — Resume the existing local work and keep the distributed build on the same resource limits.

**Inferred user intent** — Continue without throwing away compiled output, check the cost of the existing renderer and test meaningful opportunities for removing individual runtime dependencies.

**Commit (code)** — `35b6eaa` — GENODE-061 route both Blink packs through native ROMs and match symbols to actual load segments. Related GENODE-062 design commit `82d5ebd`.

### What I did

- Issued `python3 -B "$S/18-local-build.py" resume gen61-build2` from the Genode checkout. Confirmed state R for the scheduler and all eight local compiler processes that had been stopped. The job progressed beyond 20,450 of 21,193 steps. Verified `taskset -cp 1763402` still reported cores 0 through 4. A subsequent snapshot showed 29 distcc jobs, three active local cc1plus processes and 42 GiB available on this host.

### Why

- The existing build had produced most of the required objects. Starting a second Ninja would put both jobs in the same output tree. The seven earlier failures must be retried after the graph traversal finishes.

### What worked

- The V8 data allocator unit compiled as `ginprobe --objects-only --data`. SHA-256 was `b76c170cb9dd043240a87f29276fd386975a48b480b1704d62fc00fad252289b`. The isolated `packobj --objects-only --packs --measure` compiled the actual resource buffer APIs and returned document object SHA-256 `4a2f08e46c953a49a0bd78d8c295d265136ecf4929d975357f1aa86651814760`. GENODE-062’s final design has thirteen sections. Its arithmetic replay, shell examples and relative links passed. I reviewed the independent guide before delivery and pushed both tickets to the requested wesen GitHub project.

### What didn't work

- The existing unstripped Genode host program in the original checkout is from another link. The load headers differed from the running image. I rejected it for symbol attribution. It still allowed a positive test of the matcher using the adjacent stripped version. The full rebuild is needed before making symbol claims for the new image.

### What I learned

- The Chromium read-only file path uses MAP_SHARED. `Libc::Fs::mmap` duplicates an open file and requests a VFS dataspace. The new path borrows two attached spans from application-owned ROMs and passes them into `ResourceBundle::InitSharedInstanceWithBuffer` and `AddDataPackFromBuffer`. The label check and existing HTML stylesheet check independently exercise the two data sources. No networked browser source changed.

### What was tricky to build

- The deployed desktop shell and the UI use the same binary with different config ROMs. The private harness removes both VFS pack nodes from both configs. It computes logical lengths from the exact new files, preserving the whole-ROM labels. The compiler output’s `variant.json` binds the selected layout to the installed program digest. A separate bounds test sets the client length to the first byte beyond the rounded mapping, leaving Atlas intact.

### What warrants a second pair of eyes

- The marker for a rejected size must be matched within the client line, because the Genode logger adds terminal colors to errors. Test the shell and child markers independently. Confirm that the new code retains the two mappings for as long as the bundle may read them. Test combined band and resource changes only after the independent controls.

### What should be done in the future

- After the main link, use the stock image, no-NSS, direct resources, interior startup probes and bounded painting controls. The fixed section variant must preserve the RW mappings for relocation targets. The extra NOBITS trial extends the existing GENODE-056 pager only to four identified codec tables, keeping allocator state eager.

### Code review instructions

- Read `packs.patch` and run `python3 -B "$S/20-packs.py"` in the lab. It confirmed English resource ID 38965 as Reset and printed matching lengths of 231,280 and 4,279 bytes. Both HID configs and the deliberate 233,473-byte length passed structural validation. This checks syntax only. Run the negative guest control separately.

### Technical details

- `21-segments.py` checks every loadable byte before using symbols. Neither a matching file name nor an adjacent debug build is sufficient. A test against two correctly paired files passed. Using the old symbols on mem62 produced the expected `load program headers differ`. I also confirmed the stock deployed ELF contains the four extra codec sections totaling 488,496 bytes. The generated linker experiment allows 121 pages with per-table alignment. No conclusion about their use is possible until a guest exercises the program.

## Step 13: Finish the V8 host graph and match the new executable to its symbols

After resuming the interrupted build, the remaining work shifted to a Linux host program. This stage builds the V8 snapshot generator. The existing Genode cross-compiler cannot produce that program. I moved the remaining V8 Linux C++ compilation to uu and kept preprocessing and linking local.

I also built an unmodified renderer from the pinned source. It reached the first Tasks display and accepted the change to “First light”. Matching the debug symbols to the actual loadable bytes now permits per-section accounting for this build.

### Prompt Context

**User prompts** — See Steps 7, 8, 10 and 12 for the local concurrency preference, permission to use uu, and the explicit pause and resume.

**Assistant interpretation** — Keep the machine usable during compilation and check the result before assigning memory to particular C++ symbols.

**Inferred user intent** — Obtain a rebuild that can serve as the reference for small, controlled changes.

**Commit (code)** — See the commit containing this step and the matched pair in `sources/startup/build.txt` and `elf-stock.txt`.

### What I did

- Resumed the original graph, reduced local concurrency when it reached the Linux host tools and compiled a single Linux V8 object twice. Added `22-host-stage.sh` and `23-host-graph.py` beside the existing ticket scripts. Kept completed local compilation edges unchanged. Built and linked `stock61` from Genode `e9d3b36147b8a225de9b015bdb1a540d7165bd02`.

### Why

- CPU affinity alone left 32 local front ends holding approximately 18,936 MiB of aggregate RSS. RSS can include shared pages more than once. Stopping the scheduler via SIGINT left the finished outputs available. The five-job pass retained 20,521 edges and had 672 left. The second cut left 298 edges.

### What worked

- The same V8 object was 43,488 bytes, with matching SHA-256 `db845da794700bd960f64c06cd4388a235a797f58b4c45f871152980966a1812`. The final graph froze 155 local V8 objects and routed 120 potential Linux C++ rules to uu. The selected targets executed 118 of those compiles. The snapshot generator linked at step 137. Step 298 archived the complete local document library. The stock program linked in 27 seconds after the compile script returned.

### What didn't work

- The original target dispatcher did not handle Linux host compilers. uu had GCC 11.4 and this checkout had GCC 13.3. The first host probe used a command list that lacked distcc’s canonical `x86_64-linux-gnu-g++` name. The next attempt hit the previous connection backoff. I verified the compiler bytes against that name, restricted the new dispatcher to that driver and used a fresh state directory.

### What I learned

- The rebuilt executable digest is `223f382f8d198d7ea40d4b6d78c252643fb2918b7d314eee464aca6acdcf2702`. It differs from the deployed binary. Its writable load spans 4,771,568 bytes and rounds to 4,771,840 bytes. Within it, `.data.rel.ro` contains 2,965,832 bytes, of which 1,783,048 bytes are C++ virtual tables. This identifies candidate storage. Some addresses can still require loader relocation.

### What was tricky to build

- Kept preprocessing at five slots and used sixteen remote slots, half the desktop’s 32 CPUs. The temporary Linux GCC driver uses the local loader, assembler and libraries verified by SHA-256 on uu. The dispatcher runs the existing distccd through the SSH pipe. It opens no network listener. A later stage must pass the byte comparison again.

### What warrants a second pair of eyes

- The matching load test uses the unstripped and stripped programs from the same link. Do this before starting another variant because Genode reuses its link directory. Count unique occupied symbol intervals, including explicit handling of aliases and unclassified spans.

### What should be done in the future

- Test whether local relocation targets can actually be shared. Compare every new child with the rebuilt control in an identical tile. Preserve both failed controls and successful applications.

### Code review instructions

- From the prepared checkout run `bash "$S/09-build.sh" compile 5` in tmux after preparation. The optional acceleration path requires a completed local `torque_generated_definitions_jumbo_1.o`. While Ninja is stopped, run `bash "$S/22-host-stage.sh" stage` then `check` and `bash "$S/09-build.sh" compile-host`. Finish with `bash "$S/09-build.sh" link stock61` and `bash "$S/22-host-stage.sh" clean`.

### Technical details

- `gen61-remote` ran 16:25:16 to 16:29:10 EST. Only the last 298 edges and stock link are included in this elapsed time. After the successful link I removed the private 42 MiB host toolchain from uu and verified that its unique path no longer existed. The shared GENODE-010 compiler remains installed. The disposable tree stays on disk for the following links.

## Step 14: Measure startup inside Blink and identify shareable C++ tables

I compared a rebuild with the deployed application, followed by a second link with probes inside Blink itself. The stock and instrumented links reproduced the three minimal documents down to the byte of charged RAM and the hash of the tile. They also produced identical Tasks pixels on all four displays. Data from every measured phase are in the ticket.

These observations isolate several costs that appear before an application can run much JavaScript. The initial writable program data, pthread stack requests, virtual machine, document engine and private drawing surface all contribute. The V8 heap is a nested observation. Adding it as an independent charge would double count pages.

### Prompt Context

**User prompts** — See Steps 7, 8 and 12 for the request to trace initial memory, exercise different documents, use Blink instrumentation and resume compilation.

**Assistant interpretation** — Measure the transition from process entry to visible output and record a way to check every result.

**Inferred user intent** — Find costs that can be removed at their source and distinguish them from a complex JavaScript program.

**Commit (code)** — The reproducible source build is in `6682735`. Phase records, link trials and comparison checks are in the commit containing this step.

### What I did

- Ran `stockapp` and `stock` on the fresh stock build with the diagnostic libc. Built `trace61 --inside` from a thin archive containing four private replacement objects. Ran `trace` on empty, text and grid documents and `traceapp` on Tasks and the small color application. Every start used a new two-vCPU base-hw guest and the same 12 GiB memfd limit. Measured the guest PD, libc heap, live allocation classes, anonymous ranges, stack requests, native backing and raster at named transitions. The screenshot checks now cover resize order and retain a second digest for the entire 1920 × 1080 RGB frame.

### Why

- The old process-entry experiment stopped before app code. A reading just after isolate creation or the first presented frame misses both tiling and the worker’s first reply. The parent report was taken twelve seconds after each state change, the same interval as the previous protocol.

### What worked

- The eleven displayed checkpoints in the instrumented series matched the preceding child sample in bytes. The blank tile used 21,804 KiB. Its 6,428 KiB at entry, 2,152 KiB of malloc backing, 4,612 KiB of managed anonymous mappings, 2,016 KiB in requested pthread stacks, 1,536 KiB of native PA backing and 3,808 KiB of raster leave 1,252 KiB. The grid increased total RAM by 9,076 KiB with the same measured JS usage. In Tasks after the update the UI used 40,676 KiB. The worker was a separate 5,892 KiB.

### What didn't work

- The instrumented zoom and restore measured 53,248 bytes more than the uninstrumented renderer. Stock and trace also differed by one capability on Tasks. Both log the existing missing optional symbols and one failed munmap lookup. The four unresolved names were WEAK in the stock ELF. Preserve these observations and avoid claiming that every counter is exact in time or that the warning causes the full anonymous balance.

### What I learned

- Binding only the local pointer tables moved 1,444,272 bytes to read-only storage. The separately booted `fixedapp` saved 1,445,888 bytes, exactly the rounded ELF prediction. In the remaining pointer data 3,334 dynamic relocations pointed at the same pure virtual call handler. A link map paired with the pack variant found 1,153,168 bytes of named vtable sections without dynamic targets and 162,024 bytes requiring only that handler. V8’s 128-byte OFStreamBase table needs methods imported from the C++ library.

### What was tricky to build

- Verified binutils section exclusion with a two-object thin archive. The linker placed only the selected object in the read-only section and left no dynamic write. In `--vtables` I used Genode’s actual `__cxa_pure_virtual` definition from `repos/base/src/lib/cxx/misc.cc`, excluded `*ostreams.o`, and rejected any TEXTREL or dynamic write into the read-only load segment. The result rounded to 1,964 KiB writable. This is a link result until the controlled guest verifies it.

### What warrants a second pair of eyes

- The `rest` field in `profiles.txt` includes all initial program and library data. It also includes runtime metadata, other heaps, file activity and differences between requested stack bytes and allocator accounting. Subtract entry only once. The grid’s extra 4,780 KiB of anonymous mappings do not imply 4,780 KiB more live JavaScript. Tag 255 alone cannot assign them to a specific V8 space.

### What should be done in the future

- Test the larger shared table set, direct pack access, default worker stacks, deferred codec tables, native V8 backing and bounded painting separately before combining them. Compare the cost of the underlying Genode heap with its returned space.

### Code review instructions

- From the prepared checkout use `python3 -B "$S/16-ledger.py" --profile trace traceapp | cmp - "$S/../sources/startup/profiles.txt"` and `python3 -B "$S/16-ledger.py" entry entryapp stock stockapp trace traceapp`. Read the phase edits in `phases.py` and the library counters in `10-libc.py`. Review the real section map with `24-vtables.py` before the next link overwrites `build/blink/window.map`.

### Technical details

- Stock A1 before and after were 41,508,864 and 41,652,224 bytes. The trace matched these two values. At the second point V8 used 3,441,632 bytes and reported 6,115,328 physical heap bytes. The libc store held 6,533,120 bytes for 1,917,717 bytes of rounded allocations. Separate PA backing was 7,864,320 bytes. The raw `REQUEST59` events describe requests. The actual live mapping counter is `LIB61 anon`.

## Step 15: Reduce the independent window and verify each source change against the same pixels

The first combined renderer saves 9,872 KiB after the Tasks update. Genode charges the component 30,804 KiB instead of 40,676 KiB. In a tile with an empty body and a trivial script, it charges 13,448 KiB instead of 21,804 KiB. These are independent processes with unchanged worker packages.

I kept the first experiments distinct and added a separate data source to the existing Tap store. The controls establish which changes affect the child at entry, during startup, while painting or after a resize. All changes in this pass are private to the study.

### Prompt Context

**User prompts** — See Steps 7, 8 and 12 about reducing per-process memory, exercising native Genode facilities incrementally, using the fork and preserving evidence.

**Assistant interpretation** — Test interventions separately. Verify a real application change and a resize for the combined candidate.

**Inferred user intent** — Keep the UI usable, understand the cost of each strategy and stop if a reduction merely moves the cost elsewhere.

**Commit (code)** — Instrumentation and first independent controls are in `55177d6`. This step includes the additional controls, the first combination and the dashboard.

### What I did

- Ran `fixedapp`, `nonssapp`, `threadapp`, `codecapp`, `packsapp`, `dispatchapp`, `band128`, `dataapp`, `directapp` and `basecutapp` on individual images. `12-samples.py` archives metadata, hashes, parent reports and selected serial events. `26-results.py` compares the inputs, diagnostics, parent accounting and all four screen digests against `stockapp`. Added `--detail` for light dumps of Blink’s three partition roots, a brief CppHeap report and V8 heap spaces. The `detailapp` link passed the same UI checks.

### Why

- A removed dependency can simplify a port without lowering memory. Likewise, a buffer that gets freed can make a performance problem worse. I tested the private `Sliced_heap` store against a second metered library with the original store. Only the UI received the store variant. The worker stayed on its deployed route.

### What worked

- After the edit, conventional local tables saved 1,412 KiB, the larger table set saved 2,696 KiB, smaller pthread requests saved 3,008 KiB, lazy codec storage saved 468 KiB, omission of NSS saved 356 KiB, and 128-row painting saved 3,348 KiB. The first two layouts overlap. The rebuilt controls and combined renderer matched all four full-screen RGB digests. `basecut61` also reproduced the three static interiors. Native packs loaded in Atlas and Tasks. A deliberately oversized resources length was rejected before the first child frame.

### What didn't work

- Native packs added 4 KiB in the edited tile. The V8 data route saved only 192 KiB in this comparison and used 290 caps versus 205. Sliced_heap saved 2,604 KiB against its own metered control, but acquired 4,019 dataspaces by the edit versus 23, used 543 capabilities versus 207, and had a fifth pthread. The heap in that run received 49,823,744 cumulative bytes and returned 47,505,408. The meter counted 8,089,600 and 1,556,480 respectively. Cumulative operations do not measure elapsed time.

### What I learned

- The combined renderer linked with `--vtables --threads --no-nss --codecs --packs --bands`. The 128-row setting limits private pixels to 476 KiB at a stride of 3,808 bytes. An initial 800 × 768 canvas still precedes the Atlas tile. Full-screen repainting without the private raster saved 3,564 KiB in this run, but loses row comparisons. The combined trial keeps row comparisons. The smallest displayed control remains above ten MiB.

### What was tricky to build

- Changed the strict script-free control so the opt-out applies to the client only. Atlas needs its own scripting context in the same executable. A probe executed during a different private link initially found the modified app instead of the pinned input. Rerunning the source comparison after the compile tree was restored passed. The build scripts must stay serial. A first probe of the next ROM experiment also found an exact-match expectation in `phases.py`. It now recognizes the new read function explicitly.

### What warrants a second pair of eyes

- Use the matched baseline. Omitting NSS saved 348 KiB at entry and 356 KiB after the edit. Tasks at entry with the full combination used 2,908 KiB. The `LIB61 stacks` counter measures requested stack lengths. Lower numbers require stress tests before any default change. A successful local document says nothing about the networked browser’s certificate dependencies.

### What should be done in the future

- Investigate the partition difference at document installation and compare external Studio source with the existing HTML path. The first probe extracted the 341,251-byte ASCII body at offset 15,329 and rejected changed bytes. Its V8 external-string translation unit compiled. Benchmark window growth after choosing the complete renderer.

### Code review instructions

- Run `python3 -B "$S/26-results.py" profiles` and `python3 -B "$S/26-results.py" trials stockapp fixedapp dispatchapp threadapp codecapp nonssapp packsapp band128 dataapp basecutapp meterapp sliceapp`. Review the launch flags in each archived JSON file. The per-variant build flags also appear in the final guide. Compare stock and candidate before reasoning from a screenshot.

### Technical details

- Created [Inside one Blink window](https://apps.slop.f.scapegoat.dev/sculpt-mem/#/b/blink-startup) in `sculpt-mem`. `slop tap` has no alias on this host. I used `slop --server https://slop.f.scapegoat.dev on sculpt-mem`. The store accepted 265 initial events and five more, sequences 5235–5504. Batch ingestion gave the new run its ID without opening a global run. The saved source in `27-board.js` passed eight of eight data checks including 43 named stages, 12 launch configurations and the two store rows.

## Step 16: Separate Studio parsing, engine usage and pages that remain accessible

The largest individual change so far is in the way our window installs the existing Studio script. The same task package and resource archives now render with 6,804 KiB less RAM. I also tested the permission transitions in Chromium's allocator and compared the bitmap in our native pool with actual backing charges. These tests use the rebuilt Blink engine on base-hw in QEMU/KVM, two virtual CPUs, and the existing packaged Sculpt services.

### Prompt Context

**User prompts** — See Steps 7, 8, 10 and 12.

**Assistant interpretation** — Follow the repeated per-process charge down to source paths inside Blink, with stripped-down controls. Keep ordinary desktop behavior available.

**Inferred user intent** — Find the cheapest independent client that still renders a real task list and accepts an edit.

**Commit (code)** — `502b041` in the lab repository. The external script path itself first landed in `dccac63`.

### What I did

- Ran `band64`, `band256`, `scriptapp`, `tightapp`, `singleapp`, `sizeapp`, `liteapp`, `slotsapp` and `decommitapp` using `02-run.py` and `--probe-libc --zoom A1`. Preserved the four matching RGB hashes per case, parent snapshots and child statistics with `12-samples.py`. `28-detail.py` reads Blink partition roots, the C++ garbage-collected heap, each V8 space and the PA map. I added a copied-script control and two private malloc store variants for the next tests.

### Why

- Blink parses the 341,251 ASCII bytes as part of the original document before V8 executes it. Holding a reference to those bytes and installing a short script changes both parser work and string ownership. A separate test will distinguish these two effects.

### What worked

- `scriptapp` used 33,872 KiB compared with 40,676 KiB for stock. `tightapp` added the script change to the six earlier changes and used 25,544 KiB, with 157 capabilities. Screen matches were 4/4 for every new Tasks build. The three script-free interiors also matched. The blank document went from 21,804 to 20,552 KiB when main-world script was omitted.

### What didn't work

- V8 size optimization increased the measured charge by 120 KiB. Single-threaded V8 saved 1,280 KiB on this launch. Lite mode saved 920 KiB and removed the executable code charge. I left these flags out of the current combined build. `slotsapp` cost 328 KiB more than stock despite the same 7,680 KiB of backing. Only compare the bitmap experiment to its corresponding marked control.

### What I learned

- With the page groups instrumented, exactly 7,057,408 bytes remained accessible after editing. Forcing both decommit and recommit to update permissions dropped that to 2,334,720. The 128 KiB backing fell from 7,864,320 to 4,849,664 bytes. Both builds reported exactly 1,308,000 active bytes and 2,260,992 committed bytes across the three named Blink roots. These are byte totals. No object count is implied.

### What was tricky to build

- `Bit_array::get(offset, width)` returns true for any set bit. At a given power of two I count each occupied group once, including its unused tail, then confirm that the projection at the actual granularity equals the count of real RAM capabilities. I kept discard-only hints unchanged because callers can still access those addresses. The probe uses the existing lock in `pool/pool.cc`.

### What warrants a second pair of eyes

- Check whether `PageAccessibilityDisposition::kRequireUpdate` is paired on both recommit paths. Check the fixed Studio hash and delimiters before changing the shell. `app->callbacks` and the ROM owner have process lifetime in this test. The external source is limited to the packaged document and the current main world.

### What should be done in the future

- Test real groups smaller than 128 KiB. At 16 KiB the measured post-decommit map predicts 2,555,904 bytes plus a larger table and new capabilities. Compare real per-window charges and keep the six-client test separate from the single edit.

### Code review instructions

- From the ticket run `python3 -B scripts/26-results.py trials stockapp detailapp scriptapp tightapp slotsapp decommitapp` and `python3 -B scripts/28-detail.py detail detailapp scriptapp tightapp slotsapp decommitapp`. Compare with `sources/startup/trials-script.txt` and `sources/startup/engines.txt`.

### Technical details

- Added Tap events 5505–5518 to the existing explicit `startup61` stream. The CLI warned that this label had no `run start`. The server accepted all 14 events and returned the corresponding rows. Board version 3 displayed all 9 checked panels including the engine counters. The native heap tests use the Genode implementation under an isolated lab-only name because `Heap` is normally supplied by the runtime loader. They cannot affect the worker or any other component.

## Step 17: Repeat a moving sample and measure six real Tasks clients

The PA bitmap predicted savings from reducing backing size after detaching decommitted pages. A first attempt caught a change at the measurement boundary. I kept the discrepancy and repeated the case before adding it to Tap. I also ran the six-window workload on the two combined builds.

### Prompt Context

**User prompts** — See Steps 7, 8, 10 and 12.

**Assistant interpretation** — Test small backing, less inline parsing and lower overhead on real independent windows. Check each new run against the original image.

**Inferred user intent** — Give the per-client and aggregate cost with enough evidence to distinguish independent application state from six views of one document.

**Commit (code)** — `0ed64da` for the paired captures and offline checks, `502b041` for the backing variants.

### What I did

- Built `groups61` and `compact61` with 32 KiB units, four units per previous backing group. Ran both with the same marked engine. Replayed the card and Tasks growth tests on `basecut61`. Reran Tasks on `tight61` with the pinned script, the independent worker IDs and the original Atlas test shell. The Linux host generated the test document and captured the screens. The UI was rendered in the guest by our newly compiled Blink and V8.

### Why

- Changing the grouping can only save RAM in partly occupied blocks. Capturing the exact bitmap lets us predict this directly. The array of capabilities also costs RAM, even when the entries are empty.

### What worked

- With ordinary decommit, 32 KiB groups reproduced exactly the projected 7,569,408 bytes. With paired permission updates, backing was exactly 3,014,656 bytes. The repeated combined trial showed 36,909,056 bytes of private UI RAM and 240 caps at the edit. Full RGB images matched 4/4 in both attempts. A separate copied-script variant saved 5,116 KiB. The external script saved 6,804 KiB. Both charged 2,228,224 bytes to PA.

### What didn't work

- `compactapp` failed the strict parent-to-child test in `26-results.py`. The parent returned 36,909,056 bytes. Idle 28 agreed, idle 29 showed 34,779,136 and its subsequent V8 record saw 34,844,672. The reading was changing. I preserved the entire series and the audit, added pre-request serial offsets and reran as `compact2`. Idle 25 remained current across the request. Idle 24, idle 25, the two engine samples and the parent agreed. I retained the failed attempt for review and kept it off the joined Tap panels.

### What I learned

- Reducing the grouping alone saved 288 KiB of PA backing yet increased the pointer array from 32 to 128 KiB. `groupsapp` needed 392 caps versus 209 for `slotsapp`. Releasing pages actually changed which groups were occupied. The combined result used 36,044 KiB versus 41,004 KiB for the matching marked control. The code-size and timing effects of the diagnostics are separate from this arithmetic.

### What was tricky to build

- The six independent Tasks tiles use the original Fleet HTML. The synthetic split-card case replaces that document and cannot use the pinned ROM. I allowed the pinned multi-window test for `studio1` only and checked for one external-source marker per component.

### What warrants a second pair of eyes

- Check `sources/startup/growth.txt`. The six empty Tasks clients used 226.902, 177.156 and 143.484 MiB. Including Atlas gives 256.496, 200.375 and 166.188 MiB. The 34.523 MiB worker total is separate. These are 624 × 524 views. The edited single-window test is a different workload.

### What should be done in the future

- Exercise six distinct edits, compare a build without the detailed counters and measure the pressure and heap variants. Preserve a copy of the runnable candidate while cleaning temporary worktrees and private links.

### Code review instructions

- Run `python3 -B scripts/29-assess.py growth original combined6 tight6` and `python3 -B scripts/29-assess.py audit compactapp compact2`. Match the outputs to `sources/startup/growth.txt`, `sample-disagreement.txt` and `sample-repeat.txt`. Inspect the six client images in `sources/startup/tight6/screenshots/`.

### Technical details

- Tap accepted records 5519 through 5576 after the rerun. Version 4 passed 13 of 13 panel checks. The build and measurement logs were isolated in tmux under `gen61-optF`, `gen61-optG`, `gen61-qoptE` and `gen61-qoptF`. The guest tests use base-hw, two vCPUs and a new overlay per boot.

## Step 18: Measure the cost of returning storage and test the V8 pressure path

The initial heap had 6,380 KiB of backing for about 1,873 KiB of rounded malloc objects. Reducing that difference does not require replacing the libc interface. The allocator already has two paths for allocations of different sizes. I changed their thresholds in a private copy of the implementation and compared how much work each path caused.

### Prompt Context

**User prompts** — See Steps 7, 8, 10 and 12.

**Assistant interpretation** — Compare changes at the renderer, V8, libc and native Genode allocator levels. Check that their effects survive the screen update.

**Inferred user intent** — Separate the RAM a UI needs for useful work from what the allocator continues to own.

**Commit (code)** — `e8108ed` in the lab repository. The dedicated guest measurements are in `sources/startup/`.

### What I did

- Tested the stock Heap policy, a growth ceiling, a lower large-allocation threshold, their combination and Sliced_heap. `arena61.py` takes the exact Heap definition and implementation from the source tree. The generated class uses a different local symbol name to avoid interposing a private experiment on the loader’s `Genode::Heap`. Only the non-forking UI gets this malloc store. No new allocator or free-list implementation is required.

### Why

- The libc slab blocks for 1,024 and 2,048 byte classes start at 16 and 32 KiB respectively. I used those actual boundaries and capped expansion at 128 KiB, twice the normal 64 KiB large-allocation threshold. The new ceiling is expressed as 16,384 machine words in the source. Counting backing calls tests the possible cost of making allocations individually returnable.

### What worked

- The metered store retained 6,533,120 bytes after 23 requests. Capping growth alone retained 5,091,328 after 53. A 16 KiB threshold retained 3,031,040 after 493. The combination of a 32 KiB threshold and the 128 KiB ceiling retained 2,326,528 after 265. I selected that last policy for the candidate without telemetry. `lowheap` combined the earlier 16 KiB trial with the page and ROM changes. Its edited PD used 21,880 KiB. Single-thread and lite trials with 64 rows and the same store used 21,028 and 20,612 KiB. Four RGB frames matched for each build.

### What didn't work

- The first pressure link defined `FLEET_PRESSURE` but the existing four-observation trigger also checks `FLEET_PRESSURE_REPLAY`. `pressedapp` emitted no PRESS59 record. I kept it as an untriggered control and corrected the switch combination in `14-variant.py`. The rerun is `pressureapp`. The replay now expects one timing and the before, collect and purge phases in order.

### What I learned

- The empty document dropped from 1,267,488 to 953,368 live JS bytes during the pressure request, but private charge fell by only 65,536 bytes at the end of both operations. Color and dynamic text cost more after forced collection. The fuller Tasks program did benefit. Its immediate PD fell from 24,804 to 22,968 KiB and reached 23,336 KiB after editing. The guest reported 46,745 microseconds in the collection and 3,514 in the PA purge. Keep this action optional.

### What was tricky to build

- We used GENODE-059’s entrypoint, V8 `LowMemoryNotification()` and the PA `MemoryReclaimer`. The earlier control and automatic version both contain the manual command, so binary string presence alone does not establish a collection. The extra markers matter. The V8 physical estimate can fall while Genode still owns the backing.

### What warrants a second pair of eyes

- Review the class name substitution and its source-dependent cache key in `10-libc.py`. The original libc fork wiring is outside the measured UI path. `--allocator plain` selects the successful middle policy without the new instrumentation. The prototype makes no general fork support claim.

### What should be done in the future

- Use the internal heap region visitor to identify additional charges, test the uninstrumented build in alternating order, then repeat with six edited applications. Recheck all screen and parent joins after changing the policy.

### Code review instructions

- Run `python3 -B scripts/29-assess.py balance traceapp leafapp lowheap smallapp lightapp emptystore` and `python3 -B scripts/29-assess.py pressure sweep sweepapp pressureapp`. The first column is the account total. The last two columns are nested counters. See `sources/startup/no-pressure.txt` for the failed first activation.

### Technical details

- Both live small controls accepted the worker change. Color took 12,988 KiB and text 13,780 KiB. The script-free blank fell to 11,392 KiB using the release policy. I validated the stored PNG bytes and decoded raw RGB for the original C1 and D1 fixtures. The first Tap update for these controls ingested 44 records, and board version 5 returned data from all 14 panels. The compiler and guests ran serially within each tmux batch. Wall-clock frame measurements during builds remain illustrative only.

## Step 19: Account for the libc kernel heap and compare two V8 data paths

I measured the same small interactive and full Tasks workloads after moving V8 data pages to the native Genode allocator. The disappearance of the libc page counter has a straightforward explanation. Most of those bytes reappear as native data backing. I also measured the libc kernel’s private heap separately from malloc. The two heaps in this component serve different clients.

### Prompt Context

**User prompts** — See Steps 7, 8, 10 and 12.

**Assistant interpretation** — Test the direct interface under memory pressure, then identify what is still missing from an account of the UI.

**Inferred user intent** — Find a genuine reduction in per-window cost and a defensible explanation for storage that remains.

**Commit (code)** — `e53668b` in the lab repository. The private library and diagnostic configurations are recorded with each run.

### What I did

- Used `v8::Isolate::LowMemoryNotification` through the existing isolate hook and a PA purge on both data paths. Added `internal` to `scripts/29-assess.py`. Its source is the region walk in `scripts/10-libc.py` mode `system`. I inspected `Heap::for_each_region`, accumulated counts while holding its lock and emitted the result after the walk.

### Why

- The `Genode::Heap` constructed in libc component initialization provides the libc kernel, the VFS and runtime support objects. The malloc backing allocator is another instance. Treating the second as the entire cost of libc would hide the first. Conversely, a large residual is insufficient evidence for a large internal heap.

### What worked

- The new A1, C1 and D1 tests each had five regions totaling 430,080 bytes, with a largest region of 131,072 bytes. The color control left 832 KiB unassigned, text 1,592 KiB and full Tasks 3,596 KiB. The source build still matched all A1 screenshots. In the two V8 pressure pairs native data reduced the full UI by 188 KiB and the color UI by 504 KiB.

### What didn't work

- Reducing the libc anonymous count from 6,412 to 4 KiB did not remove a 6 MiB cost. The full window now held 6,144 KiB in the data pool and used 70 more capabilities. The color control replaced 4,612 KiB by 4 KiB and a 4,032 KiB data pool. It needed 42 extra capabilities. The pressure pulse also had measurable execution time.

### What I learned

- The retained difference between a color update and a text update is now quite specific. The 760 KiB difference persists even after measuring the kernel heap. `Libc::Fs::mmap` handles private file mappings with a different allocator from the configured managed anonymous mappings. Its `Mem_alloc_impl::free` gives space back to the internal range allocator. The dataspace list can still hold the storage.

### What was tricky to build

- `kernelstore` contains A1, C1 and D1, whereas the matched Tasks result emitter operates on A1. The separate accounting replay keeps the labels on all three cases. The experimental native data store must be included in that replay, because its allocation is independent of both executable backing and anonymous mappings.

### What warrants a second pair of eyes

- Check the `Trace61` counters and ensure visitor totals include only live region sizes. Inspect `sources/startup/balances-v8.txt` and `pressure-v8.txt` together. The times at the pulse and the later edited checkpoint refer to different moments.

### What should be done in the future

- Test the file pool directly. The installed application sees nine font files through VFS ROM nodes. Measure use before deciding whether any private copy should be replaced with a read-only attachment. Keep smaller trials with a different font selection as separate evidence.

### Code review instructions

- Run `python3 -B scripts/29-assess.py internal kernelstore` and `python3 -B scripts/29-assess.py balance pressureapp nativeleaf minheap nativefloor` from the ticket. The component counter reads are compared with the Fleet parent before deriving a residual.

### Technical details

- Published 52 additional numeric records to `sculpt-mem` in `startup61`, sequence 5621–5672. Tap accepted them under the explicit run label with its existing missing-start warning. The sixth revision of `blink-startup` passed 15 of 15 data checks. It now displays the reconciled ledger and explains the cost of changing data providers.

## Step 20: Remove the counters and edit six independent Tasks windows

I built the selected changes again without the new phase counters or any reduced V8 mode. The baseline and candidate used the same package, screen, input and parent-side Fleet inspection code. I tested the overall recipe as a single unit, then tested six independent clients on a single desktop.

### Prompt Context

**User prompts** — See Steps 7, 8, 10 and 12.

**Assistant interpretation** — Check the isolated renderer result in the actual application. Verify that an apparent saving is still present in several independently updated views.

**Inferred user intent** — Reduce the memory cost of a small desktop application without losing the ability to run it as a separate service.

**Commit (code)** — `fc6a716` contains the first four clean boots. The six-view results are under `sources/startup/realstock6/` and `sources/startup/reallean6/`.

### What I did

- Booted `cleanref`, `cleanlean`, `cleanlean2`, `cleanref2`, then `realstock6` and `reallean6`. The single-view boots alternated stock and candidate in mirrored order. Both use ordinary V8. Only the latter configuration uses the 32 KiB malloc threshold. The worker uses its previous library in both. I retained the image from the first edited clean candidate for a later launcher test.

### Why

- The new probes can perturb a C++ binary or change how threads are scheduled. The same application on a desktop with six independent sessions is also a more useful scaling measurement than multiplying the charge for a single view.

### What worked

- All 16 single-window comparisons matched the stock full-screen and interior RGB digests. The edited costs were 39.977, 20.637, 20.383 and 39.723 MiB. In the six-client tests each worker accepted its own task and reported generation 1. Each tile changed. The six edited tiles were distinct. The complete edited digest agreed across both guests. The six edited clients fell from 224.125 to 118.242 MiB.

### What didn't work

- The 10 MiB goal is still unmet. The elapsed times for the identified sparse edit were 3,259 and 3,240 microseconds on stock and 5,219 and 3,873 on the candidate. These combined raster and publish times suggest a trade-off but the four events are insufficient to characterize latency. The later six-window runs overlapped the incremental font builds, so I make no timing comparison there.

### What I learned

- The shell fell from 29.594 to 23.219 MiB with six clients. It runs the Blink executable under another role. The lean configuration therefore changes two sets of accounts even though only the six clients receive the private malloc library. Six workers added 34.523 MiB either way.

### What was tricky to build

- An uninstrumented UI has no idle phase for joining its heap. `29-assess.py visual` reads only the parent and the normal display records. I used the changed row signature to recognize the edit. The frame number may vary across boots. With the multi-window run the final edit has six layers, just like the previous state. I separated it from the growth data so it cannot change the 1-to-6 comparison.

### What warrants a second pair of eyes

- Inspect the edited screenshots and compare the titles. The array of child instance and version tuples must persist through the changes. Check that the table identifies the Atlas charge apart from the independent clients. An average over six windows and the slope from one to six describe different quantities.

### What should be done in the future

- Repeat this pair with immutable font mappings if the file-pool experiment succeeds. For a performance trial use a long fixed sequence of updates with a separate warm-up period, and pair tests on a quiet machine.

### Code review instructions

- Run `python3 -B scripts/29-assess.py visual cleanref cleanlean cleanlean2 cleanref2` and `python3 -B scripts/29-assess.py edited realstock6 reallean6`. `growth original combined6 tight6 realstock6 reallean6` verifies the inputs and per-tile comparisons used in the saved growth table.

### Technical details

- The first two edited full screens have digest prefix `e47143074609`. UI sums including Atlas were 253.719 and 141.461 MiB. UI client capability sums were 1,204 and 1,040. Tap accepted 20 records at sequences 5673–5692. All 17 panels passed the data check on revision 7.

## Step 21: Measure the separate file pool and borrow read-only fonts from ROM

The remaining charge suggested an additional investigation. Genode libc contains two different mmap allocation mechanisms in this Fleet configuration. The anonymous path I had measured earlier does not see the private file mappings made on behalf of the font system. I added a second observation point and tested whether preserving the file in ROM would remove the pool's charge.

### Prompt Context

**User prompts** — See Steps 7, 8, 10 and 12.

**Assistant interpretation** — Instrument the code below Blink if it can explain the charge still present after reconciling the browser and platform counters.

**Inferred user intent** — Find out what is duplicated per window and test a practical way to share the same immutable bytes.

**Commit (code)** — `fc6a716` contains the probe and mapping change. `6867579` includes the first matched guest results. This entry extends them with both smaller controls.

### What I did

- Read the exact packaged `fs.cc`, `file_operations.cc` and `libc_mem_alloc.cc` and the Genode ROM file system. `debugfs -R` on partition 3 showed nine ROM fonts and no writable device in `/fonts`. Verified the deployment using `font61.verify` and checked the three transformation anchors before invoking the compiler. Built `filemeter`, `fontrom` and `cleanfont` in separate private libraries. The first pair applies the same 32 KiB and 128 KiB heap policy and counts calls to both mapping paths.

### Why

- `MAP_PRIVATE` was handled with a fresh block from `mem_alloc()` followed by `pread`. The return path frees the block inside its allocator, which retains the pool. Without file instrumentation this cost is easy to attribute to unrelated engine memory.

### What worked

- `filetasks` and `fonttasks` saw the same ICU request and the same 22 private font requests. The original expanded by 756, 604, 624 and 624 KiB. The ROM case borrowed all 22 and allocated zero file-pool backing. Total RAM fell from 20,872 to 18,244 KiB and UI capabilities from 179 to 173. The kernel heap stayed at 420 KiB. All four RGB comparisons matched in both boots. `filetiny` and `fonttiny` agreed on color at 12,284 KiB. Text fell from 13,232 to 12,480 KiB.

### What didn't work

- The first transformation stopped with `AssertionError: ('component.cc', 'namespace Trace61 { Count heap,')`. The earlier store counter had already changed that declaration. I corrected the single-match check to include those counters. The initial font-list experiment using only Vera removed inputs, so it could not answer the same question as the new pair.

### What I learned

- The 10,719,232 byte ICU file already used a shared mapping. Neither the number of file opens nor the sum of requested lengths predicts private storage. Four pool expansions explain 2,608 of the 2,628 KiB removed. Only 992 KiB are still unassigned in this instrumented Tasks launch.

### What was tricky to build

- `Fs::munmap` can use the existing VFS reference and detach path when given an attached file. The experiment reuses this implementation. The attachment must be read-only. I checked the named ROM input set at deployment and confined the choice to read-only whole files at offset zero on a read-only descriptor.

### What warrants a second pair of eyes

- Review `font61.py` alongside the exact `Fs::mmap` and `Fs::munmap` bodies used by the image. The allowlist is appropriate only for this isolated, immutable layout. Generalizing this to a mutable file provider would require an explicit immutability contract.

### What should be done in the future

- Repeat complete guest launches without the added counters. Test a larger list and record the cost of the worker separately.

### Code review instructions

- Replay `python3 -B scripts/29-assess.py fonts filetasks fonttasks filetiny fonttiny`, then compare `balance` for the same cases. Check the file pool expansions in `sources/startup/file-pool.txt` and `font-small.txt`.

### Technical details

- `30-check.py` reuses the existing replay commands. It checks tracked tables and compares decoded screen and interior hashes. Tap update 8 imported 30 rows with the explicit `startup61` label. All 18 panels returned data, including the table that separates the file pool, libc kernel and unexplained charge.

## Step 22: Separate V8 starting capacity from the live application

I repeated the same edit and resize with the initial young generation changed at isolate creation. The smaller setting gave a useful diagnostic result, but the capacity did not remain constant. A separate script-free program let me test the 10 MiB goal without treating an empty JavaScript world as the cost of displaying static content.

### Prompt Context

**User prompts** — See Steps 7, 8, 10 and 12.

**Assistant interpretation** — Determine whether a window needs its starting allocation and how much of it is attributable to the application.

**Inferred user intent** — Keep the interactive runtime functional and explain the limits of the budget after drawing the UI.

**Commit (code)** — `173ca5e` contains the V8 change, the original comparisons and the larger-list driver. This step adds the last small controls and the repeatable clean sequence.

### What I did

- Probed the changed object separately with `--objects-only`. Linked variants with one and two 256 KiB V8 pages per initial semispace. Used `29-assess.py young` to compare heap spaces and parent charge before and after an edit, expansion and restore. Built an uninstrumented version. Added `31-reproduce.sh` and generated two plots with `32-figures.py` after testing Matplotlib with the Agg backend.

### Why

- Reducing an initial value preserves the usual growth path. A hard heap limit or a forced collection changes the conditions that a real application experiences. The clean runs use ordinary V8 threads and code generation.

### What worked

- The measured one-page launch used 16,328 KiB at the edit versus 18,244 KiB with four initial pages. The small static controls displayed a blank page and text at 9,640 and 9,964 KiB. The live cases used 11,520 and 11,972 KiB. `30-check.py` replayed the additional tables. Tap accepted 89 records in update 9. All 19 panels returned data.

### What didn't work

- The original source anchor failed with `ValueError: expected one source match for '  params->array_buffer_allocator = g_array_buffer_allocator;'` because the assignment occurs twice. I selected the site using the `allow_atomics_wait` context. Two initial pages actually used more RAM than four in the recorded edit. A forced collection in `fontlite` took 98,509 microseconds to reach 15.50 MiB.

### What I learned

- The one-page setting allowed a 1,024 KiB new space before the edit. V8 reduced that to 256 KiB at the edit. The four-page setting also shrank on resize. The starting value describes only the construction of the heap.

### What was tricky to build

- Comparing the parent with V8 required selecting the last complete idle sample at each report. For the text control one smaller anonymous allocation coincided with another thread allocation. Looking only at one map would have overstated the benefit.

### What warrants a second pair of eyes

- The small static program omits the binding and the two small live programs use a constrained Lite configuration. Only the clean Tasks experiment tests the full application and normal V8 execution together.

### What should be done in the future

- Repeat with uninstrumented programs, compare the complete displays and grow the real task list. Track the worker and the view separately. Verify the same program in six protection domains.

### Code review instructions

- Read the `young_pages` change in `14-variant.py`, then compare `young.txt`, `young-small.txt`, `balance-floor.txt` and `pressure.txt` in `sources/startup`. Run `python3 -B scripts/30-check.py` on the archived data.

### Technical details

- `31-reproduce.sh run` starts each series with a fresh image, an overlay and two virtual CPUs. The host keeps only the selected base for `02-run.py --play` in the final sequence.

## Step 23: Compare complete desktops, longer lists and six independent edits

The clean study now covers all four launch and resize states, two repeated list lengths and two six-tile screens. The larger workload exposed both a memory increase and a previously invisible drawing error. I kept those as separate results.

### Prompt Context

**User prompts** — See Steps 7, 8, 10 and 12.

**Assistant interpretation** — Apply the candidate to the full Studio application and confirm that the same clients receive and display independent changes.

**Inferred user intent** — Give an application developer a reliable size for an edited window and evidence about how that size changes with use.

**Commit (code)** — `7179180` and `653643f` contain the replay commands, earlier observations and the comparisons of the V8 configurations.

### What I did

- Ran `bash scripts/31-reproduce.sh run` in tmux session `gen61-qoptJ` from the source checkout. The stock controls were between two launches of the new candidate. Saved the clean image hash, six screenshots of the one-window tests and both six-window frames. The initial offline replay included the full comparison at four stages, both list repeats and six independent workers.

### Why

- One synthetic page says little about a client that receives many updates. The application limits the list to 100 items, so the experiment checks each generation from zero through that limit.

### What worked

- The new pair used 16.840 and 16.816 MiB at the first edit. Both controls used 39.723 MiB. In the six-edited-client experiment the sum fell from 224.125 to 98.133 MiB. Each worker group used 34.523 MiB in total. The whole desktop matched both before and after editing all six windows. Replaying `31-reproduce.sh collect` from a fresh shell passed. Tap version 10 accepted the 17 new records and showed data in 20 of 20 panels.

### What didn't work

- The original check combining both builds failed at `AssertionError: romref` in `filled`. At ten tasks five pixels differed, at 100 tasks ten pixels differed. Every change was at most one channel level. The comparison now reports exact cross-build distances and still demands identical repeat frames. Editing the running shell script caused its final return to read part of the collection block. It raised `FileNotFoundError` for the still uncollected six-client JSON. I verified all six raw stages then ran the complete collection separately.

### What I learned

- The stock UI reached 65.32–66.08 MiB by 100 tasks, the candidate 39.28–39.52 MiB. The checkbox edges lie precisely at local y=192 and 640. They are the beginnings of 64-row bands. Running the same program with a full-height buffer matched stock at both list lengths.

### What was tricky to build

- I first placed the affected pixels near the scrollbar based on their x coordinate. Reviewing the full desktop showed they belong to the left edge of the list. The first edge-patch build raised `error: ‘border’ was not declared in this scope` because an insertion with zero lines of context was displaced by the earlier resource change. `git diff -U0 --inter-hunk-context=1` kept the loop header as an anchor. The rebuilt object and the final link passed.

### What warrants a second pair of eyes

- Inspect the two complete captures with `33-scroll.py` and look for hidden differences on other documents. The 100-task frame shows the first portion of a scrollable list. The 100 worker responses and the complete generation trace check the full update sequence.

### What should be done in the future

- Verify an overlapping raster that clips its outer pixel row and repeat the fixed-count toggle at two list sizes. Use the original F6 pressure action at the end of the longer run.

### Code review instructions

- Read `final-clean.txt`, `filled.txt`, `filled-reference.txt`, `scroll.txt`, `edited-final.txt` and `growth-final.txt` under `sources/startup`. Run `30-check.py` from the ticket. `32-figures.py` reads the same table emitters as Tap and produces the chart comparing the two axes of growth.

### Technical details

- The retained `reduced` parent has SHA-256 `1e16956eac34f075164113115df8663ad254397282d8988b9e46652e36193487`. I tested the replacement against the same packaged HTML with the same two CPUs. The timing samples cover the sparse edit and are not end-to-end response times.

## Step 24: Correct raster edges and animated state, then measure memory after 100 toggles

The long list let me reproduce a second visual error and separate two memory effects. Drawing a band with a one-pixel neighbor fixed the checkbox edges. React was already receiving every requested state. The remaining stale meter was caused by how the host handled Blink animation requests. I also measured the amount a long-running UI could return on explicit pressure.

### Prompt Context

**User prompts** — “how much libc could we get rid of?”, “what was the big payoff?”, “which of these have potentially adverse effects on other dimensions?”

**Assistant interpretation** — Explain the change in the default application, including the work it moves elsewhere and the risk of treating an allocation peak as permanent.

**Inferred user intent** — Preserve normal behavior in a smaller renderer and give its user enough evidence to choose which changes to retain.

**Commit (code)** — Genode `0b74c02` and `91b80bf` on `github/genode-061-startup`. Ticket `8af284e` records the first failing frames and the controls.

### What I did

- Compared whole buffers and 66-row buffers with 64 rows published and one neighboring row at each edge. Rebuilt the scheduling experiment with `AppChromeClient::ScheduleAnimation` and a check of the earliest pending deadline on each existing Studio timer event. Replayed 100 toggles both after one insert and after 100 inserts in the same application. Used `--manual` in the diagnostic build so that F6 activated the existing GENODE-059 pressure action exactly once after the final capture.

### Why

- The full-height buffer identified the cause of the five and ten small RGB differences. Holding the row count constant removed one variable from allocation growth. The visible state after two and 100 toggles must correspond to the same worker result.

### What worked

- All 7,232 host damage cases and the C header check passed. The two guarded list captures had zero differing pixels. The scheduled build also produced the initial screen again at toggles two and 100 for both lists. Its six edited tiles matched the original screen. I verified the two pushed Genode commit IDs against the fork and replayed `31-reproduce.sh --small-stacks collect` including the three pressure stages.

### What didn't work

- Checking the initial and final images of the original toggles exposed a remaining meter at y=96. The 100-item fixture differed over a 9 × 7 pixel rectangle. Its width transition needs another frame. The code had inherited an empty animation scheduler. I first compared the second and hundredth toggles, kept that control, then required an exact initial-to-final match for the correction. The first pressure grouping also failed `assert name not in roots` when F6 generated three additional dumps before the next idle pulse. I used the existing `JSHEAP window` record to delimit the idle dump.

### What I learned

- In `churnlist`, another 100 toggles took the UI from 39,932 to 54,864 KiB. The pressure control went from 55,256 to 42,592 KiB at V8 notification, then 42,080 at PA purge and 42,208 at the settled report. GC took 83,955 microseconds and the purge 7,444. On `churnone`, the client reached 22,224 KiB with only one item.

### What was tricky to build

- The original patch composition changed member order relative to the compiled prototype. The overlay comparison stopped at `AssertionError: document.cc`. Anchoring the two Studio fields after `click_time` recovered identical source bytes for `document.cc`, `document.h` and the main application. The native C++ code now comes from the same two tested commits and their ticket patches.

### What warrants a second pair of eyes

- The two guard rows do not prove equality for every image filter. The timer tests cover settled progress states and make no claim about smooth playback. The 100-toggle experiment shows retained capacity and pending collection work. It does not establish a leak.

### What should be done in the future

- Keep the conservative stack control as the runnable configuration. Compare the stock and selected editions after real edits and publish the application and system tradeoffs.

### Code review instructions

- Read `33-scroll.py`, `coverage.txt`, `fixed-count.txt`, `cycle.txt` and `schedule-six.txt`. Run `30-check.py`. `34-linkage.py` follows the new UI-specific manager route with the module reader from GENODE-062. The offline checker verifies the recorded digests and counts.

### Technical details

- The original UI import graph contained 324 matching names. Removing NSS dropped 34 indirect names. The new graph has 251 direct matches including 42 pthread names, plus 39 indirect matches. The direct list contains 242 functions and nine objects. Tap update 11 added the fixed-length controls and final six-client measurements. All 21 data panels returned values.

## Step 25: Verify the 1,008 KiB default in the guest and in the retained launcher

The best earlier configuration and the configuration we chose to keep answer different questions. The earlier run reduced Chromium’s stack requests to the Genode libc default of 256 KiB. This is attractive on an empty window. We have no worst-case observation of stack use on the relevant native call paths. The retained experiment therefore leaves the Chromium requests at 1,008 KiB. I checked the actual request size in a separate build so that the claim does not depend on a command-line switch alone.

The other question is whether a small UI at its first edit remains small. I gave the retained build the same title, resized it, added items through the 100-task limit and changed the newest task 100 times. The last frame matched the frame before those changes. The application used substantially more memory to show it.

### Prompt Context

**User prompts** — “ok smaller stacks should be default 1008 also.” “then write the report and then call do yu think we are at a point of diminishing returns?” “what's the toggles mean?”

**Assistant interpretation** — Keep the upstream 1,008 KiB stack request as the default of the lab image. Keep the 256 KiB comparison explicit. Report sustained behavior alongside the first edit and finish this investigation.

**Inferred user intent** — Make a reasonable tradeoff for an interactive prototype, quantify the cost of that choice and identify where further work has a better chance of paying off.

**Commit (code)** — [5bbffc9](https://github.com/wesen/2026-12-15--genode-falkon-sel4/commit/5bbffc912deed1bff03931918d5da0f693c6a48d) selected the stack policy and [91b80bf](https://github.com/wesen/genode-sculpt/commit/91b80bf873bac5b7e95640c324b464994a1028e9) contains the experimental animation fix. The measurements and replay checks accompany this entry.

### What I did

- Used the prepared tree from `09-build.sh` at e9d3b36147b8a225de9b015bdb1a540d7165bd02. The tmux job `gen61-normal` linked `normal61` and `normalobs61` from the same source-built Chromium, Blink and V8 units as the earlier trials. The flags are in `31-reproduce.sh`. I omitted `--threads`, kept both rendering corrections and the single initial semispace page setting, and used the private UI library built with `10-libc.py`. The underlying Genode image, infrastructure and resources are inherited from the prepared GENODE-060 lab. No third-party prebuilt renderer was substituted.

### Why

- The chosen stack setting needed an independent test. A four-thread observation in one build is insufficient to predict the net charge on another launch. The first edit, list limit, reversal of a visible checkbox change and six separate workers exercise substantially different states.

### What worked

- The tmux job `gen61-qoptN` ran `bash "$S/31-reproduce.sh" run` serially on two vCPUs. I ran the matching `collect` step. The two normal UI charges after the first edit were 19.027 and 18.820 MiB. Both matched stock at all four checkpoints. At ten and 100 tasks there were zero different pixels out of 2,073,600. Six edited client charges summed to 114.066 MiB against 224.125 MiB for stock. The six-worker sum was 34.523 MiB in both cases. The ready and edited six-client screenshots matched stock.

### What didn't work

- Using the same list and ending in the same state did not keep the charge constant. On the default build the first, second and hundredth changes cost 44.012, 47.461 and 60.309 MiB in the UI, from 44.152 MiB at the start. The worker stayed at 6.781 MiB. The UI used 126 more capabilities at the end. Calling this a leak would require evidence about object lifetime beyond these observations.

### What I learned

- A toggle calls `tasks.toggle(100)` through the operator and reverses the completion flag on the newest item. The driver checks the returned identifier and the next committed generation before making the next call. Fifty complete and undo pairs take the original task list back to the same image. This isolates update history from the number of tasks. It does not require driving the mouse.

### What was tricky to build

- The 91.4 ms collection and purge that returned 12.74 MiB belong to the earlier `purgefull` run with smaller stacks. The measured retained image contains no automatic purge on this path. Another distinction is between presentation time and response time. The two new 111-row paint and publish intervals were 3,817 and 4,334 microseconds. They contain no end-to-end timing of the worker or JavaScript.

### What warrants a second pair of eyes

- Check the parent snapshot against the idle engine sample in `normalprobe.json`. There are 3,096,576 bytes in three reported stack requests, or 1,032,192 bytes each. This counter measures backing for the tracked requests. It does not tell us the deepest call on any stack. The complete charge of 19,484 KiB already includes storage occupied by the reported V8 objects.

### What should be done in the future

- Stop optimizing this first-edit target for now. The 348 KiB gain from smaller PA groups came with 88 more capabilities. An investigation of the 16.16 MiB increase at a fixed task count would need a retention profile over repeated collection cycles. A trusted panel group could instead use one document with separate Genode views when the panels need no independent authority.

### Code review instructions

- Run `python3 -B "$S/30-check.py"` from the ticket or a clean checkout. The new section checks both linkage inventories, default series, row counts, current and historical multiview data, six full-screen and interior image hashes, and the account table. Inspect `default-visual.txt`, `default-toggles.txt`, `default-account.txt`, `default-growth.txt` and `default-six.txt` in `sources/startup`. The three control images are recorded separately from the retained image.

### Technical details

- I booted the retained raw disk from the source checkout with `python3 -B "$S/02-run.py" --play none A1` in tmux session `gen61-play`. The operator returned 1 for adding “First light”. GENODE-006’s `04-monitor.py` captured the 1920 × 1080 display and stopped the guest. Its decoded RGB SHA-256 equaled `9b5bbf5cca4923d45edfade77fa3eaf69abe7886fde9712dfd4b09087c5bc2cc`, matching `normal-after.png`. The job exited successfully. I also corrected the stale image name in the launcher's help text. The raw disk SHA-256 is `b5f26758396ecabdf522112381ed58bbb8a0eecf4f69d3a784f9ec68abc7ddaa`.

## Step 26: Publish the default comparison, check the evidence and retire the test builds

I treated the retained launch as the result a reader should be able to reproduce. Report 04 starts with its two-boot mean and closes with a detailed ledger for one client. The older 16.83 MiB measurement remains useful as a controlled experiment with smaller thread stacks. It would give the wrong expectation for someone launching the saved image today.

I kept the charts and raw tables together. The markup for the report is the source for both the reMarkable upload and the vault publication. The Tap board shows the original diagnostic counters alongside the measurements of the retained desktop.

### Prompt Context

**User prompts** — “then write the report and then call do yu think we are at a point of diminishing returns?” “what's the toggles mean?”

**Assistant interpretation** — Write a complete technical account, explain the update experiment in terms of the visible UI, and bring this pass to a close.

**Inferred user intent** — Leave a testable result, the limits of the evidence and a clear recommendation. Avoid carrying the disk usage of an entire Chromium development build into the next experiment.

**Commit (code)** — [98b8d97](https://github.com/wesen/2026-12-15--genode-falkon-sel4/commit/98b8d978cdf5071c4735d4a4a8b3a3289a46a5e2) includes the guest samples, checks, dashboard, fourth figure and publication program. The fourth guide and closure accompany this entry.

### What I did

- Completed the second reading of the report, added the stack and cap counts, distinguished observed RAM from V8 object counters and included the actual operator path. The review and first drafts stay under ignored ticket-local storage. The published text includes 13 sections, four charts, four screen captures and the reproduction commands. It uses the measured full application to explain why the static 10 MiB result does not generalize.

### Why

- The report needs to answer three different questions. How much memory is charged for a new view? How does that change with six clients? What does a running application retain after updates? The first answer alone could hide the strongest remaining reason to investigate runtime memory.

### What worked

- The final batch added 42 new observations to run `startup61` on [Tap](https://apps.slop.f.scapegoat.dev/sculpt-mem/#/b/blink-startup), sequences 5847 through 5888. Board version 12 passed both the preview and stored data checks. Each of its 21 data panels displayed a value. `35-publication.py` resolved 86 local paths and verified eight images. The reMarkable client acknowledged `OK: uploaded GENODE-061 - Reducing private memory in independent Blink windows.pdf -> /ai/2026/12/20/GENODE-061`. This confirms the upload, without a device sync check.

### What didn't work

- Tap continued to warn that this existing named run had no explicit start event. The batch was accepted. I checked earlier batches before writing the new records and compared panel row counts afterward. I did not replay existing samples or send another copy of the batch. The docmgr close command also left the body of the ticket index showing “active” after updating the metadata. I synchronized the text with the completed status.

### What I learned

- With the intended stack policy the code still saves 52.4% at the first edit and renders the stock screens. The single largest isolated change is script delivery at 6.64 MiB. Code reuse, memory ownership and the number of isolated components can matter more than changing the allocation API. The repeated update experiment gives a concrete question for later work without assuming that 16.16 MiB is a leak.

### What was tricky to build

- The central checkout and the renderer branch are different repositories. I verified the remote `sculpt-source` and `genode-061-startup` refs before removing the two clean ticket worktrees. The detached `b61-stage` worktree contained ignored build and depot outputs. The `b61-render` worktree contained the already published renderer changes. Both were removed with non-forced `git worktree remove`. The branch and the checked-in patch copies remain available. The unrelated UI worktree was left alone.

### What warrants a second pair of eyes

- Check that the timing, reclamation and first-edit figures refer to the correct builds. The default uses a per-application library and a source-built Blink binary installed only in the test image. The host launcher check was headless. It exercised the operator and captured an actual display. I did not manually type into a GUI window.

### What should be done in the future

- For a repeat run use the guide's build procedure with the existing prepared source, SDK and depot. The stage tree, linker intermediates, libc build outputs, obsolete binaries and older raw disks have been deleted. Retain `sources/local/normal/desktop.img` as the current 061 launcher input until a verified replacement is available. Preserve GENODE-060’s `desk62.qcow2` and `mem62.img` together.

### Code review instructions

- Start with [the guide](../design-doc/04-reducing-private-memory-in-independent-blink-windows-on-genode.md). Run `python3 -B scripts/30-check.py` and `python3 -B scripts/35-publication.py` from this ticket. Both passed again after the cleanup. `docmgr task check --ticket GENODE-061 --id 7gdk`, `docmgr ticket close --ticket GENODE-061 --status complete` and `docmgr doctor --ticket GENODE-061 --stale-after 30` completed with all checks passing.

### Technical details

- Before cleanup the stage, branch and ignored local directory used 13,938,507,776, 67,104,768 and 14,410,555,392 allocated bytes. After cleanup the local directory used 1,128,488,960 bytes. The difference is 25.41 GiB. Host free space rose from 116 to 141 GiB. Removed the `cleanlean`, `reduced` and `visible` raw image copies, generated renderer binaries and packs, extracted binary copies and eleven generated libc build directories. Kept the manifests, logs, source recipes, review notes, all measurements and the verified raw disk. `sha256sum -c` passed before and after. `qemu-img info --backing-chain` confirmed the independent raw image and the original GENODE-060 chain. Report source SHA-256 at upload was `ed9842f4c554c7b0afd2ca0a5f9b9753efa6cec19f3483428cd0bc1fbca945bc`.
