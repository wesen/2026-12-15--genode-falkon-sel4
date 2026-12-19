---
Title: Implementation diary
Ticket: GENODE-049
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Record the Fleet lifecycle, presentation and memory alongside KVM counters.
LastUpdated: 2026-12-19T14:38:07.612655254-05:00
WhatFor: Measure Slop workloads and verify code sharing.
WhenToUse: When studying process startup and input on Atlas.
---

# Implementation diary

## Step 1: Locate the observation points in Fleet and the loader

I resumed the desktop work at the current release. The manager already logs useful events but the original profiler has a different stop condition and its component memory query expects the previous manager.

### Prompt Context

**User prompts (verbatim)**

> Ok, continue the work. ccommit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> Also I don't know if you can do shared memory / reuse the code memory of v8 and chrome blink in new processes, etc...
>
> commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> When finishing a big milestone,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

> also create a ticket for - Profiling: Extend our existing SQLite-based observability tooling to cover the new Fleet architecture.
>
> and if necessary also add slop-computer apps to the mix.

> ok add a ticket for the HTTPTLS stuff too. For the new tickets, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.

**Assistant interpretation** — Measure the running desktop and teach the capture method in the new ticket.

**Inferred user intent** — Make an engineering decision about process memory using attributable evidence.

**Commit (code)** — Source baseline 7c32875, ticket baseline b475b44.

### What I did

- Read the original recorder, console, manager, policy, loader, ROM server and the existing desk42 release log. Created GENODE-049 and the companion GENODE-050.

### Why

- Keep the familiar database and extend the console in place. Relay and Desktop Notes provide two existing Slop workloads.

### What worked

- The SQLite window-function probe returned version 3.45.1. readelf -lW shows an RX region of 0x73f3bcc in blink_window and 0xcbd410 in js_service.

### What didn't work

- The command `mkdir -p "$today"/GENODE-049--*/sources/local` made an empty literal wildcard directory because its parent pattern had no existing child path. The automatic reviewer blocked rmdir as a possible ticket deletion. I left it empty and resolved the real ticket explicitly. No files were lost.

### What I learned

- The executable is a ROM mapping candidate. Writable initialization follows a different path.

### What was tricky to build

- The inner init report excludes Atlas and the depot. Its totals cannot measure the entire system.

### What warrants a second pair of eyes

- Check package epoch and UI attribution at restart. Inspect actual backing identity before claiming sharing.

### What should be done in the future

- Add a fixture-only run mode and inspect the backing object in a private diagnostic build.

### Code review instructions

- Read the guide, then compare file.h and Cached_fs_rom::Session_component::dataspace with the installed policy.

### Technical details

- The experiment uses synthetic app content. No Pi credentials are needed.

## Step 2: Join the live manager, presentation, memory and cache observations

The live calibration run reached all six application windows and eight workers. It demonstrated one backing object for Blink windows and a second large file for the shell. The same guest accepted a synthetic note and survived a Tasks relaunch.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Account for cached executable memory and measure a real key and a click.

**Inferred user intent** — Understand the costs that survive repeated launches.

**Commit (code)** — Diagnostic release from 7c32875. The exact build and collector are included with this checkpoint.

### What I did

- Added a Fleet mode and an observer to the GENODE-010 recorder, with checks in scripts/02-test.py. Built the GENODE-017 private cached_fs_rom probe and started desk49 from a fresh overlay. The standard source-built Blink and standalone V8 depot files remained unchanged.

### Why

- The server can identify a single allocation across sessions. Customer-visible feedback requires an independent framebuffer observation.

### What worked

- Both Fleet tests and three existing serial tests passed. The trace showed object 41 with six live references to blink_window, object 5 for desktop_shell and object 3 for js_service. Verified the note and Monitor screenshots.

### What didn't work

- `ls "$ll49"/*notes*` reported `No such file or directory` because the 042 HMP wrapper sets its own output directory. Copied the two calibration captures and switched to the underlying GENODE-006 --frames option. The Notes log actually says `blink Notes ready total=0 unread=0`. Fixed the observer for subsequent runs. The esbuild warning `The value for "imports" must be an object [package.json]` occurred for the staged manifest and did not prevent installation.

### What I learned

- The earlier reviewer rejection was resolved by checking the literal directory contained only two empty directory entries and archiving it intact under ignored sources/local. Doctor passed. A separate shell link now looks like the largest avoidable duplicate.

### What was tricky to build

- First measured a fresh guest to calibrate an empty Notes page at 1920x1080. The key removes the placeholder. The pointer submits a note and removes the empty-list message. Excluded caret and pointer regions. A manual pause separates calibration from unattended runs.

### What warrants a second pair of eyes

- The ROM reference count includes server session guards. It is not a count of unique processes. Classify it alongside the init report.

### What should be done in the future

- Evaluate a common Blink binary with an operator-selected Atlas role and no expansion to app capabilities.

### Code review instructions

- Inspect scripts/01-replay.py and 010/scripts/10-serial/fleet_db.py. Re-run python3 -B scripts/02-test.py, then inspect the trace around a Tasks restart.

### Technical details

- desk49 measured the key in 39.001–61.820 ms and note submission in 467.148–490.310 ms. Its paused timeline is excluded from automatic A/B comparisons. The diagnostic SHA-256 starts with 639e2d71483d. No live model access.

## Step 3: Combine the Atlas and application executables and test the live console

With both components already linking the same libdocument.a, building a shared library was unnecessary for this case. I selected the shell behavior in one executable using the package configuration. The window manager still makes its decision using the exact requesting identity.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Replace a duplicate code image while keeping every protection domain.

**Inferred user intent** — Make repeated launch cheaper and make the resulting data available while the replay runs.

**Commit (code)** — ec06d41 — Use one Blink executable for Atlas and Fleet clients with distinct package roles. Recorder checkpoint 7742791.

### What I did

- Moved the shell implementation to blink/src/app/blink_window/atlas.cc and removed the separate link. Renamed the shell's Window record to Mounted_view to avoid two definitions of Local::Window. The shared target uses the existing small-chunk pool. Staged Atlas with atlas: yes and updated image audit and build scripts. Added the Fleet panel to the existing local console.

### Why

- One program with distinct per-process configuration reuses the existing Genode cache. Atlas now uses the window pool policy too, so resident deltas cannot be attributed exclusively to one code segment.

### What worked

- The unified pack checked 27 ELFs. The clean public overlay reproduced tree 3a5b87d34c4f8ff98552985a6d9e7ac3508a1d1f. pnpm run build and node scripts/04-console.mjs cache49 8749 passed. The latter exercised both the new guest and phases01, an older recording.

### What didn't work

- `bash .../GENODE-023--*/scripts/01-window.sh` first produced `error: reference to ‘Local’ is ambiguous` at input_session/client.h:29. Moved the early declaration to namespace Atlas. A temporary scheduling command using `bash batch.sh` hit `line 7: t: unbound variable` and was fixed before launching the run. `python3 -Bu scripts/01-replay.py trace49 .../unified.img` lost its sampler during a concurrent image pack with `sqlite3.OperationalError: database is locked` at profile.py:84 and serial_db.py:62. I excluded trace49. A closed-database read in the restricted sandbox also produced `sqlite3.OperationalError: unable to open database file`. Read closed, checkpointed databases using an immutable URI, and live ones via the local console.

### What I learned

- The interrupted trace's SQLite quick_check returned ok. It does not establish what held the lock. A new serial replay, cache49, successfully finished with seven Blink references and nine service references.

### What was tricky to build

- Aligned the second writer with the recorder's synchronous=NORMAL and used the existing Studio operation deadline for both busy timeouts. The controlled sequence excludes concurrent image packing. Real guest output uses the same first-paint message as Folio, so I removed that misleading milestone for Fleet clients.

### What warrants a second pair of eyes

- The role is selected by trusted config. Verify the unchanged exact-label routes before changing package policy. The guest sends sparse first-paint telemetry for twelve frames, not a complete stream of frames.

### What should be done in the future

- Compare repeated production images without ROM instrumentation. The single successful rerun does not prove the earlier lock cannot recur.

### Code review instructions

- Check the shared package archives and readelf headers. Compare the console panel with SELECT * FROM fleet_latest and group the ROM table by server and object. The browser test covers desktop, narrow width and event navigation.

### Technical details

- cache49 uses 2 vCPUs, 12288 MiB, demand-backed memfd, source-built Blink and standalone V8. The closed capture contained 14 children and Tasks epochs 4 and 9. No raw operator messages enter SQLite.

## Step 4: Repeat the release comparison, verify a separate launcher disk and publish the evidence

I ran four production-image replays, with a fresh writable disk each time. I used the diagnostic images to establish memory identity separately. The largest repeatable change is the removal of one file transfer and its cache backing.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Verify the outcome, preserve reproducible measurements and publish the full technical account.

**Inferred user intent** — Let an engineer verify what improved without relying on an estimate from an ELF size.

**Commit (code)** — Genode ec06d41, ticket integration c45b21c, public overlay 7825429, go-go-parc d20015f.

### What I did

- Ran scripts/01-replay.py against the old b6a88ea1 release (before49, again49) and the combined 8befd2e5 release (shared49, repeat49). Checked the seven CSV exports with scripts/05-extract.py. Captured the virtual display and live console. Verified the separate seed path with scripts/06-boot-test.sh.

### Why

- The earlier paused boot and the instrumented builds answer object identity questions. Separate uninstrumented boots reduce interference in the comparison. Each run uses source-built Blink and standalone V8 from the prepared depot, with no Qt runtime or live inference.

### What worked

- All six retained databases returned quick_check ok, two input intervals, nine launches and fourteen children in their last report. Both release comparisons read about 129 MiB less from the virtual drive. QEMU mean RSS in idle_monitor declined by 133.44 and 138.77 MiB. Relay's first frame averaged 1.447 versus 0.906 s. The headless launch test confirmed Relay ready, a separate backing path and a clean shutdown.

### What didn't work

- The data did not show a repeatable idle CPU or note-submit improvement. The second combined note submission bracket was 516–551 ms. Restic counters were unavailable, so the analysis uses host pressure and notes the uncertainty.

### What I learned

- The inner init report changed much less than host RSS. The charge for the executable cache falls outside that report. Atlas also adopted the smaller backing chunk policy, which remains a confounder for precise RSS attribution.

### What was tricky to build

- A clock skew between captures and old logs would mislabel events. I used an origin stored in the run and checked uninstrumented hashes. The console reads active WAL data, while the export requires closed checkpointed recordings. The 042 launcher now accepts an optional image and keeps the overlay and logs beside it.

### What warrants a second pair of eyes

- First presentation is a host-stamped log event. The HMP time brackets cover the visual transition of the chosen region. These are distinct endpoints. The Atlas frame may be behind the management overlay.

### What should be done in the future

- Continue the filesystem queue investigation in 017. Trace persistent note operations across the worker, Records and the timer. Implement and qualify the guest HTTPS path under 050.

### Code review instructions

- Read design-doc/02, then compare sources/backing.csv, runs.csv, children.csv and idle.csv. Run the Fleet and serial tests and use scripts/04-console.mjs cache49 8749 against the local server.

### Technical details

- Compared the 5,067-word article and report bodies and verified all three PNGs byte for byte. Validated eight repository links against the overlay. The reMarkable cloud accepted the guide and report at /ai/2026/12/19/GENODE-049. The only remaining lab server from this milestone is the loopback Observatory in tmux session console49.

## Step 5: Separate host residency from Genode resource accounting

I replayed the combined image in wired49, a fresh fixture guest, and observed host mapping statistics concurrently with the existing Genode init reports. The full desktop occupied about 1,961 MiB of QEMU RSS. The Linux lock counters stayed at zero.

### Prompt Context

**User prompts (verbatim)**

> why so much resident memory? does that mean its all wired up, or just reserved?

> can we measure from within genode? wouldn't that be more informative? do we already?

**Assistant interpretation** — Check which part of guest RAM is backed, identify the processes charged for it and test the limits of both measurements.

**Inferred user intent** — Distinguish virtual reservations, quota, physical backing and nonpageable memory.

**Commit (code)** — Source ec06d41 and harness 87c54d6. Shared image 8befd2e5 using the prepared source-built Blink and standalone V8.

### What I did

- Ran 01-replay.py wired49 using shared.img and 07-resident.py wired49 under tmux. The observer follows the recorder's QEMU child and aggregates only sizes and counters. It reads the latest report label for context. The preserved host CSV uses KiB and microseconds. The child CSV uses bytes, counts and microseconds.

### Why

- The previous recorder used the process stat RSS and could not distinguish guest mappings from other QEMU memory. Checked Linux's [proc documentation](https://docs.kernel.org/filesystems/proc.html) and the guest accounting path.

### What worked

- The 12,288 MiB memfd mapping averaged 1,900.59 MiB resident over the ten samples between 64,909,014 and 74,909,235 us. Process RSS averaged 1,960.78 MiB. VmLck, VmPin and smaps Locked were zero in all 85 samples. The post-interval full init report showed 842.88 MiB for six views and 254.79 MiB for eight workers.

### What didn't work

- A read using sqlite3.connect with mode=ro&immutable=1 on wired49.db returned `sqlite3.OperationalError: no such table: finished`. A nonempty WAL still held the final transactions. Using mode=ro without immutable gave finished=1 and quick_check=ok. No partial export was used.

### What I learned

- In repos/os/src/lib/sandbox/child.cc, pd.stats() supplies the RAM and capability budgets. The view uses stats.ram.used. base-hw clears newly allocated RAM dataspaces. The guest charge is distinct from the virtual address range, JavaScript liveness and Linux residency.

### What was tricky to build

- The host sample label names the latest published report, not the current state of the process. Fleet retired Tasks at 75,277,207 us and began restarting at 76,080,703 us. The host captures at 75,696,719 and 76,735,622 us cannot establish a stable stopped plateau. The stopped Genode report showed 925.59 MiB, down 172.08 MiB from full.

### What warrants a second pair of eyes

- VmPin is a process-level counter. It cannot exclude every short-lived kernel pin. No per-object liveness can be deduced from a RAM charge.

### What should be done in the future

- Capture outer Sculpt resource reports at the same transitions as the inner ones. Attribute private allocations through dataspace size and lifetime, native allocators and V8 heap counters. Avoid adding nested charges twice.

### Code review instructions

- Inspect sources/residency.csv, sources/resident-children.csv, repos/gems/src/app/sculpt_manager/main.cc::_report_components, repos/os/src/lib/sandbox/types.h and the Fleet graph in policy.js. In the guest, Monitor displays the inner children and Atlas Components displays the outer graph.

### Technical details

- At idle_vault the VM already averaged 866.36 MiB RSS including 807.46 MiB resident guest RAM. The full desktop therefore added about 1,094 MiB RSS. The baseline includes the vault itself. The run ended with QEMU stopped.
