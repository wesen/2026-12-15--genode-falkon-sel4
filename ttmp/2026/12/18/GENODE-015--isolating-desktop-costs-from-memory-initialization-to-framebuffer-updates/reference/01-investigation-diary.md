---
Title: Investigation diary
Ticket: GENODE-015
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Platform change, test evidence and investigation decisions."
LastUpdated: 2026-12-18T14:46:19.568698329-05:00
WhatFor: ""
WhenToUse: ""
---

# Investigation diary

## Step 1: Move daily development to base-hw and define the measurement order

The primary desktop now runs the same applications with the Genode kernel. All three recorded boots produced both first-frame markers. A separate interactive smoke test captured the Chromium browser beside Folio after navigating to example.org. The six requested investigations remain open.

### Prompt Context

**User prompt (verbatim)**

```text
make base-hw the primary desktop dev platform.

Then create a new ticket to investigate:

  In priority order:

  1. Memory initialization. Separate kernel object creation, memory clearing and physical host memory
     allocation.

  2. Kernel benchmarking. Run seL4 IPC microbenchmarks under our exact KVM configuration.

  3. Genode RPC benchmarking. Measure real cross-component calls, dataspace attachment and capability
     transfers.

  4. Executable delivery. Investigate the remaining two seconds spent loading Chromium.

  5. V8 startup and execution. Measure isolate creation, context creation, snapshots and JavaScript throughput
     independently.

  6. Graphics presentation. Test selective framebuffer updates inside the guest. The host-side experiment
     already reduced writes from 229 MB to 246 KB for a synthetic sparse-update workload.

---

before though, answer question: NOVA still active? why did sculpt move away from it?
```

**Assistant interpretation** — Answer the NOVA question first, change the actual launch and measurement defaults, then create an ordered investigation ticket.

**Inferred user intent** — Provide a quicker daily system while retaining the seL4 controls needed for meaningful comparative measurements.

**Commit (code)** — 5f2394d — Use the verified base-hw Chromium desktop by default and retain seL4 controls

### What I did

- Checked upstream NOVA activity and the Genode-specific alex-ab/NOVA r10 branch pinned by repos/base-nova/ports/nova.port. Consulted the [Sculpt release rationale](https://genode.org/news/sculpt-os-release-26.10). Built desktop hw with GENODE-014/scripts/06-pack-hw.sh, switched try-web and profile.py, and expanded check-launch.sh. Created this ticket through docmgr and added the six tasks in order.

### Why

- The earlier kernel comparison used Falkon. The development workload is the Qt-free browser with Folio and standalone V8 services. I rebuilt the boot image against an identical staged application manifest to avoid changing both workload and kernel.

### What worked

- All 41 files matched the seL4 reference manifest. The packer examined 37 ELF files. The three recorder runs reached both frames at 11.102, 11.150 and 10.380 seconds. Running bash scripts/smoke.sh primary14aweb from the source tree using the ticket script path produced a second content frame and HTTP 200. The dry launcher verified the two defaults, CPU override, reference, fast and trace selections. The serial ingestion suite passed three tests.

### What didn't work

- curl -fsSL 'https://api.github.com/repos/genodelabs/nova/commits?per_page=2' returned HTTP 404. The local port named alex-ab/NOVA instead. The official navigation screenshot still shows boxes in several non-Latin lines. Page success did not fix font coverage.

### What I learned

- The first frame of Folio arrived before the browser in all three runs. GENODE-014/scripts/phases.py recorded zero mapping failures and zero ROM flush markers for the three base-hw boots. These observations alone cannot attribute the boot improvement.

### What was tricky to build

- The root filesystem had about 1.3 GiB free before packaging. I probed a temporary private directory in /dev/shm, then copied the existing build, packer and checker there so readback could run without a second persistent image. I shared the original depot and boot template. The manager patch was reversed and git diff verified restoration. The quota include skips the seL4 archive replacement for base-hw.

### What warrants a second pair of eyes

- Verify the image path and backend for historical comparisons. The recorder defaults changed, so seL4 trials should always pass --image. The GTK arguments were checked with a dry launch. Interactive actions were sent to a headless guest using the monitor.

### What should be done in the future

- Work through tasks.md in order. The first question is how much physical memory is cleared or newly backed inside the initial seL4 object creation interval. Both kernels provide capabilities. Neither the memory quota nor the boot result demonstrates how much host RAM a process used.

### Code review instructions

- Read GENODE-014/scripts/01-reproduction.md and sources/primary-hw.txt. Compare the two manifests. Run bash GENODE-013/scripts/check-launch.sh with the full ticket path. Inspect the screenshots in GENODE-014/sources/screenshots/primary14aweb-*.png. See this ticket’s design document before collecting a new run.

### Technical details

- QEMU used KVM, Q35, host CPU, memfd, 8192 MiB, two vCPUs and disposable disk writes. Source-built Chromium and standalone V8 came from the prepared local depot. I repackaged the already compiled application binaries. I did not rebuild either engine. Raw boot databases remain with the GENODE-010 recorder. The derived series is in sources/primary-hw.csv.

## Step 2: Deliver the intern guide and inventory the actual link inputs

I traced a guest boot from its physical memory allocation to the point where a user can inspect an application frame. I delivered the guide first. I also measured disk usage and expanded the observed link response file because the deployable browser depends on a much larger build tree.

### Prompt Context

**User prompts (verbatim)**

```text
ok, let's continue with the  next ticket and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.


then, implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
```

- how much data did we generate withourbuilds and images and stuff?
- what's package depos?
- whyis it sobig ?
- what files oes it reference?
- did we modify upstreaam sources and in that case, did we keep track ofthepatches? did we patch inside the depot?

**Assistant interpretation** — Implement the measurement plan in task order and retain reproducible controls.

**Inferred user intent** — Determine what makes desktop development slow and identify changes supported by measurements.

**Commit (code)** — 94cf405 supplied the ticket and initial design. The current checkpoint adds the guide and inventory.

### What I did

- Added the second design document and bundled it before the measurement plan. The cloud confirmed “OK: uploaded GENODE-015 - Profiling Sculpt from physical pages to visible frames.pdf -> /ai/2026/12/18/GENODE-015”. This confirms cloud delivery only.

### Why

- The new reader needs to separate a kernel transition, a service call, a dataspace mapping and a visible update before interpreting the timings. The build investigation also needs to distinguish runtime dependencies from link inputs.

### What worked

- docmgr doctor passed. One du traversal measured 99.06 GiB in sculpt-lab and 0.97 GiB in the research repository, excluding the earlier V8 checkout. A 64 KiB zero-file sparse test left the length unchanged and consumed zero allocated blocks. Applied fallocate --dig-holes only to build/x86_64/var/run/sculpt_image.img and confirmed the same SHA-256. Allocated space fell from 1.1 GiB to 485 MiB.

### What didn't work

- The first tar tf ... | head -4 archive probe emitted “tar: stdout: write error” after the consumer stopped. The follow-up uses a full tar comparison. Initial extension totals counted hard-linked libraries twice. Recounted by inode.

### What I learned

- The two depots use 43.8 GiB. The QtWebEngine build accounts for 31.4 GiB and its source for 4.74 GiB. Browser linker files include 4,345 direct objects and 1,104 thin archives pointing to other objects. The expanded set contains 12,717 unique object paths and the archives, totaling 14,999,860,338 bytes.

### What was tricky to build

- Static archive members are referenced by path. They can be required to link without ending up in the executable. The storage inventory uses allocated bytes, whereas the input list uses file lengths.

### What warrants a second pair of eyes

- The Genode tree has six existing modified files and an untracked split_browser experiment. I kept these outside the commit. The script-based patches and checkout state deserve separate treatment.

### What should be done in the future

- All 25 cached cproc/src archives matched their unpacked entries under tar --compare. Extra Python caches exist. Local recovery copies of the six edits and 16 untracked files are in ignored sources/local/checkout.patch and split-browser.tar. Reverse apply --check passed. Use separate build trees for private patches. Keep uncommitted checkout changes intact.

### Code review instructions

- Run python3 -B scripts/00-browser-inputs.py from the Genode source directory using the full script path. Inspect the TSV and the input .rsp in GENODE-010/sources/local/observed. Compare the two Markdown documents with the ordered task list.

### Technical details

- The 41-file desktop runtime manifest remains unchanged. The previously compiled Chromium inputs and V8 archive came from source. The framework uses prepared depot components. No new engine was compiled for this step.

## Step 3: Instrument retype and control host page allocation

Nine KVM boots cover two reset sizes, eager and demand-backed memfd, base-hw and an uninstrumented seL4 control. In every instrumented boot the guest reset 6,157,725,696 bytes. Kernel accounting places 99.55–99.76% of the measured decode interval inside reset. This includes host work and time descheduled.

The recorder now supports preallocation with the same backing type and optional block statistics. The 50 ms sample interval resolves less than two percent of the earlier 2.77 second span. Actual sample boundaries are in the CSV.

### Prompt Context

**User prompt** — See Step 2.

**Assistant interpretation** — Implement the measurement plan in task order and retain reproducible controls.

**Inferred user intent** — Determine what makes desktop development slow and identify changes supported by measurements.

**Commit (code)** — 3ed2ead (guide and audit), implementation in this commit

### What I did

- Built two private seL4 kernels with the same GENODE-014 clock. Bracketed reset and creation inside retype and collected QMP and host data. Reproduced the CSV from nine completed databases.

### Why

- Counting created frames alone confounds the cost of clearing them with the cost of installing their capabilities.

### What worked

- The six instrumented runs agree on 7,955 completed batches and 2,028,373 children. Eager allocation reduced in-span minor faults from about 1.46 million to zero or one.

### What didn't work

- The first build rejected a nested extern for retype_lab_char under -Werror. Moved its prototype to file scope. The first counter print split a serial marker, so output now follows the terminating newline. The first export raced the final control database and was repeated after COMPLETE.

### What I learned

- The 8 GiB physical address ceiling excludes 2,063,249,408 bytes of ordinary ranges. The resource difference between kernels still has a residual.

### What was tricky to build

- Track restarted calls and avoid adding nested reset and creation clocks to their parent. The CSV bits column denotes frame size. The build directories identify reset chunk size.

### What warrants a second pair of eyes

- Reset includes preemption checks and host scheduling. The longest page-chunk run accumulated 4.22 seconds of runnable delay.

### What should be done in the future

- Repeat on a quiet host before changing any kernel default. Account separately for boot objects below the address ceiling.

### Code review instructions

- Read scripts/01-memory/instrument.py with sources/01-memory/runs.csv. Verify the hashes in identity.txt. GENODE-013 check-launch.sh and three serial tests passed.

### Technical details

- The measured page and demand arms use 4 KiB and 256 B reset chunks respectively. Caller-visible completion implies init was reached. Empty observations on base-hw and the control are intentional.

## Step 4: Compare kernel message passing with Genode RPC and mapping

A bare seL4 root task and two Genode components test different layers under the desktop virtual hardware configuration. The accounting clock explains a large part of the IPC penalty. A two MiB mapping still costs considerably more on seL4 with the experimental clock.

Detailed build and investigation notes accompany both datasets in sources/02-ipc/diary.txt and sources/03-rpc/diary.txt.

### Prompt Context

**User prompt** — See Step 2.

**Assistant interpretation** — Implement the measurement plan in task order and retain reproducible controls.

**Inferred user intent** — Determine what makes desktop development slow and identify changes supported by measurements.

**Commit (code)** — 3df2c96 (retype instrumentation), IPC and RPC in this commit

### What I did

- Tested two seL4 clock implementations with accounting before and after activation across 16 boots. Ran eight Genode boots including two pager probes.

### Why

- Raw synchronous IPC omits Genode capability handling and the first access to a newly attached dataspace.

### What worked

- The accounting-active median fell from 48,980 to 4,300 TSC ticks per empty pair. The exported RPC measurements compare byte-for-byte with the table recomputed from observations.txt.

### What didn't work

- RPC builds initially failed because Service was ambiguous and create_builddir rejected pre-created directories. Renamed the service type and created only the parent directory.

### What I learned

- A single observed pager dispatch can install hundreds of page mappings. Capability quota did not count individual transfers.

### What was tricky to build

- Preserved the desktop kernel configuration and used the same timestamp bracket on both microbenchmark clients. Measured pager dispatches in separate boots.

### What warrants a second pair of eyes

- The change in exits agrees with clock placement. QMP counts lack exit reasons. Review timestamp serialization on the intended processor.

### What should be done in the future

- Trace mapping and unmapping batches separately if the seL4 path is optimized.

### Code review instructions

- Follow sources/02-ipc/report.txt, then inspect scripts/03-rpc/include/bench.h, the test client and sources/03-rpc/measurements.csv.

### Technical details

- 101 groups of 1,025 measured pairs per boot. Genode reports per-operation totals divided by 97 iterations for each primitive.

## Step 5: Follow the browser executable and measure two guest workloads

Four base-hw boots varied cached_fs_rom packet capacity with the same 41-file desktop manifest. Three boots exercised real V8 snapshots in the monitor service. A separate browser ran both presentation modes on the same fixture. The package helper updates one named executable in a private image and reads it back.

See sources/06-pixels/diary.txt for the graphics build, failed framebuffer experiment and verification procedure. Also removed three trailing blank lines identified by git diff --check in the IPC sources.

### Prompt Context

**User prompt** — See Step 2.

**Assistant interpretation** — Implement the measurement plan in task order and retain reproducible controls.

**Inferred user intent** — Determine what makes desktop development slow and identify changes supported by measurements.

**Commit (code)** — 032774e (kernel and component benchmarks), application probes in this commit

### What I did

- Paired normal and half-sized file-system packets in reverse order, logged QMP block counters and traced guest transfer stages. Used a private V8 service for cold and warm controls. Exercised the compiled guest presentation callback.

### Why

- Separate delivery waits from memcpy, JS bootstrap from execution, and framebuffer writes from visible latency.

### What worked

- All transfers copied 203,114,448 bytes. The 328,540-byte snapshot restored twice in every boot and every checked call returned 32,640. All 24 settled captures matched the corresponding reference state.

### What didn't work

- An unrestricted sel4 to hw replacement changed a path and selected an uninstrumented server. Restricted substitution to repository and kernel fields and checked the binary marker. A guest run field collided with the database name, so the exporter uses script_run. The first framebuffer readback replaced the buffer and faulted. Reused its existing capability instead.

### What I learned

- Packet acknowledgement accounted for 95.16–98.56% of the guest fill. The warmed built-in path beat both restores on median measured initialization. Row selection reduced writes 56% but raised reads.

### What was tricky to build

- Serial arrival and guest TSC brackets differ. Read the QMP boundaries and guest fractions separately. No guest reported a second browser request in this series.

### What warrants a second pair of eyes

- The first selective pass experienced substantial host pressure. Snapshot order is fixed. Neither treatment justifies a default change.

### What should be done in the future

- Measure the file-system queue below cached_fs_rom and the first executable mappings. Test cold snapshot boot in separate processes before shipping a custom blob.

### Code review instructions

- Compare sources/04-rom/identity.txt with the two staging records. Inspect scripts/05-v8/startup.inc and scripts/06-pixels/01-reproduction.md. Verified deploy.h is clean and QEMU has exited.

### Technical details

- Kept the normal server, built-in V8 startup and full updates in the development image. Only the private image packer accepts the additional Tcl hook.

## Step 6: Publish results and document the boundary of source recovery

Published “Where the Sculpt desktop spends its time” in go-go-parc, Research/2026/12/18, commit 1929309. The vault includes the full1-r capture, verified against the ticket PNG. The ticket reference adds local reproduction commands and the inventory identifies every tracked patch and outstanding source path.

The six measurement tasks are complete. Experiments with insufficient benefit remain private variants. The development desktop stays on two-vCPU base-hw.

### Prompt Context

**User prompt** — See Step 2.

**Assistant interpretation** — Implement the measurement plan in task order and retain reproducible controls.

**Inferred user intent** — Determine what makes desktop development slow and identify changes supported by measurements.

**Commit (code)** — 8f2b6ff (application probes), 1929309 (vault)

### What I did

- Recomputed the memory, ROM, V8 and RPC tables from their inputs. Ran shell syntax checks and inspected gitlinks, symlinks, patch paths and depot manifests.

### Why

- The source question requires distinguishing upstream archive contents, checked-in code, generated output and uncommitted work.

### What worked

- All four CSV comparisons passed. Both ROM packages have identical application manifests. git apply -R --check succeeded against the local checkout, git diff --binary matches the saved SHA-256 and tar --compare matched all 16 untracked files.

### What didn't work

- A status listing piped to head returned 141 with pipefail after head closed the pipe. Rechecked with git ls-files --modified. The data comparisons had already succeeded.

### What I learned

- The lab’s depot/cproc/src points to the audited genode-26.10 tree. Its bin directory contains generated output. The local browser source entry points into the working checkout.

### What was tricky to build

- An archive comparison covers its members only. The audit cannot prove historical immutability, and the local backup hashes cannot restore files by themselves.

### What warrants a second pair of eyes

- Review the six outstanding edits and separate split_browser experiment before treating a new clone as equivalent. Their contents remain local.

### What should be done in the future

- Follow the outstanding transfer through queueing and loader mapping. Reassess snapshot costs with cold processes.

### Code review instructions

- Read reference/02-experimental-results-and-reproducibility.md alongside sources/source-audit.txt. Verify docmgr doctor and compare origins. No guest is running.

### Technical details

- The full article is at Research/2026/12/18/ARTICLE - Where the Sculpt desktop spends its time.md. The guide upload log confirms cloud delivery only.

## Step 7: Recover the live browser work and reconcile the two entry points

The original audit covered the packaged sources and one Genode checkout. I expanded it to linked worktrees, nested dependency checkouts and the existing ticket scratch files. The working checkout and the research submodule initially agreed on 70c179b, but only the former held the pending browser changes. I committed the original split experiment first so its patch against the earlier browser remains available.

### Prompt Context

**User prompt (verbatim)** — “ok, keep a copy of all patches in our repo, and like I don't know if we lready have clones for it all? but yea, please do a clean job. Keep a diary writeup and a document in the ticket with a precise writeup of all the things we changed and where to find them.”

**Assistant interpretation** — Preserve the outstanding work in Git, keep independent patch copies and write recovery instructions in GENODE-015.

**Inferred user intent** — Recover the working experiments even if a local build checkout disappears.

**Commit (code)** — Genode d1b6aaa (split process), d5a3460 (sparse pool and corrected overlay)

### What I did

- Compared git worktree list, checked the submodule and reviewed the outstanding six files and 16 split-browser files. Ran the existing sparse allocator probe in tmux and evaluated split_browser/generate.py overlays().

### Why

- The original split patch still applied cleanly after the sparse edits, yet generated a pool initialization before the declaration of env. Compared the result with the tested main.cc and regenerated just the affected patch.

### What worked

- All nine split patches passed a zero-fuzz dry run. The corrected window matches build/split-browser/genode_browser/main.cc byte for byte. The GN entry contains one pool initialization. The allocator probe printed PASS earlier and PASS fresh, with undefined imports for reserve, release, set and zero on both objects. Both commits reached github/sculpt-source.

### What didn't work

- An initial shell probe ended the Python heredoc with PY;head and failed with SyntaxError. GNU patch rejected a process substitution with ‘File /dev/fd/63 is not a regular file’. Repeated with a regular preimage from git show. Kept the rejection in ignored local scratch.

### What I learned

- The HTML control branch differs from 06ebda6 only in the Falkon profile. Morbo's change is generated by tool/prepare-sculpt-boot. The QtWebEngine archive contains a modification to sysctl.cc relative to its nested Git commit.

### What was tricky to build

- git status can refresh a nested vendor .git/index. tar --compare then reported ‘Mod time differs’ and ‘Contents differ’ for that index. A second complete QtWebEngine comparison excluding only the index returned MATCH. No delivered source differed.

### What warrants a second pair of eyes

- The allocator compilation reported unused-variable warnings. The split experiment has an independent process entry point. These checks did not rebuild the entire browser or boot a guest.

### What should be done in the future

- Retain the clean recovery procedure with the archive, together with the precise limits on repeatability.

### Code review instructions

- Inspect the two Genode commits in order and compare the sparse patch for the main window with split_browser/generate.py. Check the gitlink and allocator probe here.

### Technical details

- The earlier no-hardlink probe git clone -qn --local failed with ‘Invalid cross-device link’. git clone -qn --no-hardlinks followed by git read-tree, git apply --cached and git write-tree exactly reproduced the first commit tree.

## Step 8: Verify the archive against independent source trees and recover older evidence

The fork and research repository now have distinct roles. The fork retains the working history. The parent repository also contains a numbered patch per commit, byte-identical patch files for the experiments and kernel port, vendor patches, and separate diffs for external variants. The guide identifies their respective bases.

I recovered the older split-browser notes before classifying the local scratch directories. I kept the exact evidence filenames referenced by the diary. Later screenshots with new names will still appear in Git status.

### Prompt Context

**User prompt** — See Step 7.

**Assistant interpretation** — Make the source changes independently recoverable and document how to review them.

**Inferred user intent** — Have a clean project checkout and precise recovery evidence.

**Commit (code)** — d91c2c9 (gitlink and probes), a16ae1a (archive), 4ee434a (diaries, earlier tests and evidence)

### What I did

- Created scripts/08-patch-archive.py, ordered and hashed the changes, and used temporary Git indexes to compare generated trees. Checked the GitHub submodule pointer in a fresh clone. Restored GENODE-011 step 2, the GN excerpt, GENODE-012 probe sources and 37 screenshots. Related the guide to the four manifests and verification script.

### Why

- A snapshot of only the modified files would omit earlier versions of the patch sets. A copy of only the submodule would still require the fork. The archive can reconstruct the release-relative tree with ordinary git apply.

### What worked

- Verified all 222 SHA-256 entries, all 55 intermediate trees and the 56 raw Genode patches. The eight variants matched their recorded trees. Applying the 12 seL4 port patches with strip level three yielded f7f89e8bd6724b13460f60d03ee464daf971756f. git clone --depth=1 --recurse-submodules --shallow-submodules fetched the expected gitlink. A separate real git apply --index replay on the clean 04b91c7 checkout matched ea801fa2f1e18e1b547ac905d6179a259adf44fa.

### What didn't work

- git diff --cached --check flagged literal unified-diff context as trailing whitespace. Preserved the bytes with attributes scoped to archived patch and diff files. docmgr task check --ticket GENODE-015 --id 06dl reported ‘ticket ambiguous’ because the verification clone inside sources/local contained a second index. Moved my temporary clone outside the ticket tree and repeated the operation successfully.

### What I learned

- The earlier pool diary was identical to the existing entry, and the local public trace excerpt matched the checked-in copy. Kept one version of each. The 233 surplus captures remain on disk with exact filename exclusions. Local build directories and raw logs are excluded.

### What was tricky to build

- The original research submodule was shallow and lacked the release tag. Fetched sculpt-26.10 explicitly. Repeated the entire sequence from the independent release-only checkout to rule out relying on the patched tree. Kernel verification now uses the port as an object donor and works without the test build copies.

### What warrants a second pair of eyes

- The HTML control, Morbo and prepared vendor trees intentionally retain their original local contents. They have recorded diffs with distinct bases. Replaying them as a single stack would be incorrect.

### What should be done in the future

- Run the independent replay again when creating a later dated archive. Continue using named source commits and advance the parent gitlink after publication.

### Code review instructions

- Read reference/03-source-changes-and-patch-recovery-guide.md. Run the documented checks, inspect series.tsv and variants.tsv, and compare changed-files.tsv to the release diff. Verified local links in the guide, root README, ticket index, three recovered ticket READMEs and the restored split diary. docmgr doctor --ticket GENODE-015 passed.

### Technical details

- The final tree has 216 changed files. Verification covers source identity, modes and symlinks. It does not reproduce build products or prove runtime behavior. The earlier measurement article and performance evidence remain unchanged.
