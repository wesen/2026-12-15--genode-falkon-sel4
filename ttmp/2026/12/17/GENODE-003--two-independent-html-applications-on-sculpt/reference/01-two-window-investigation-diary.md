---
Title: Two window investigation diary
Ticket: GENODE-003
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/gems/experiments/html_window/src/app/html_window/entry.cc
      Note: Component teardown
    - Path: repo://genode/repos/gems/sculpt/deploy/html_duo
      Note: Dual deployment
    - Path: repo://ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/scripts/03-check-lifecycle.py
      Note: Serial verification
    - Path: repo://ttmp/2026/12/17/GENODE-003--two-independent-html-applications-on-sculpt/scripts/04-check-frames.py
      Note: Client-region comparisons
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-17T07:47:03.500463681-05:00
WhatFor: ""
WhenToUse: ""
---

# Two window investigation diary

## Step 1: Design and deliver the intern guide

I traced the existing application, GUI routing and resource reports before changing code. The design uses two child names and one host binary. The guide is the pre-implementation plan.

### Prompt Context

**User prompt (verbatim)**

> Ok, create a new docmgr ticket, and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, implement, and commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Assistant interpretation** — Implement the two-component experiment proposed after GENODE-002 and keep the design and evidence together.

**Inferred user intent** — Teach a new contributor how to reproduce and assess the lab.

**Commit (code)** — Baseline `5ed3453`.

### What I did

- Created GENODE-003 with docmgr. Related four source files and wrote the guide with three diagrams, pseudocode and a keyboard test.

### Why

- Two views in one Qt process would give a single PD account. Separate children let us observe both accounts.

### What worked

- `remarquee upload bundle` returned `OK: uploaded GENODE-003 Two HTML applications on Sculpt.pdf -> /ai/2026/12/17/GENODE-003`.

### What didn't work

- No delivery failure. The upload confirms cloud acceptance only.

### What I learned

- `child.cc` generates used directly from PD statistics. The manager model retains assigned and available values instead.

### What was tricky to build

- Distinguishing the parent grant from usage required following the report back to `types.h`.

### What warrants a second pair of eyes

- Check that measurements are available even when a child exits and that the two ROM routes select different bytes.

### What should be done in the future

- Build the duo profile and compare both kernels.

### Code review instructions

- Begin with the related files and the GENODE-002 source manifest.

### Technical details

- The 8192 MiB guest adds one 2048 MiB budget to the earlier 6144 MiB guest.
## Step 2: Build two packages and instrument the runtime

I preserved the original profile and added duo with two independently named packages. The new host compiled and the seL4 manager linked. This checkpoint covers the build changes before guest validation.

### Prompt Context

**User prompt** — See [Step 1](#step-1-design-and-deliver-the-intern-guide).

**Assistant interpretation** — Implement the two-component experiment proposed after GENODE-002 and keep the design and evidence together.

**Inferred user intent** — Teach a new contributor how to reproduce and assess the lab.

**Commit (code)** — Guide `c5ef301`, Genode `4ef3167` and `0d50549`.

### What I did

- Added the profile, complete service routes, a fixed pair of generated documents, distinct argv and window titles. Added Ctrl+Q through QShortcut. The manager reads the two nested used fields and separately records exit codes.

### Why

- Sharing a binary controls the code version. Two private raw archives let each program open the same pathname with distinct contents.

### What worked

- `bash -n` accepted the scripts. `./tool/build-sculpt-source build duo` created the host. The generated HTML and configurations contained alpha/41/1 and beta/100/10.

### What didn't work

- `git diff --cached --check` reported `new blank line at EOF` on the guide. I also discovered empty docmgr headings. Removed both from the tracked guide and delivered a second PDF without overwriting the first. `OK: uploaded GENODE-003 Two HTML applications on Sculpt Reading Edition.pdf -> /ai/2026/12/17/GENODE-003`.

### What I learned

- The Qt port includes QShortcut. Linking the host tested the shortcut constructor and signal connection against the target libraries.

### What was tricky to build

- The manager must use Number_of_bytes for RAM. Both clients have the same binary and ROM file names, so each package points at its own raw archive.

### What warrants a second pair of eyes

- The document generation uses exact substitutions against the existing HTML template. Check both outputs after template changes.

### What should be done in the future

- Confirm the seL4 disk readback and run both guests.

### Code review instructions

- Review the generated package loop and `Sculpt::Main::_handle_runtime_state`. Run `./tool/build-sculpt-source build duo` from the prepared source tree.

### Technical details

- The build runs in `tmux -L sculpt-lab` session `duo-build`. Window widths are 464 pixels, leaving 48 pixels per half screen for margins and decoration.
## Step 3: Find two failures at the desktop boundary

Both clients started on base-hw. Input went to the expected child and the values remained independent. Qt geometry requests left the windows overlapping. The planned shortcut failed its first guest test.

![Original desktop](../sources/screenshots/initial-hw-01-ready.png)

![Both values after switching back](../sources/screenshots/initial-hw-05-return.png)

![Beta still accepted Enter](../sources/screenshots/initial-hw-07-beta-still-active.png)

![Separate seL4 runtime nodes](../sources/screenshots/initial-sel4-components.png)

### Prompt Context

**User prompt** — See [Step 1](#step-1-design-and-deliver-the-intern-guide).

**Assistant interpretation** — Implement the two-component experiment proposed after GENODE-002 and keep the design and evidence together.

**Inferred user intent** — Teach a new contributor how to reproduce and assess the lab.

**Commit (code)** — Genode `0d50549`, project `0dbe2f7`.

### What I did

- Compared the 174 binary file manifests and checked the rendered values. The seL4 component graph showed both names. On base-hw I sent `ret`, `meta_l-tab`, `ret` and `meta_l-tab` via QEMU.

### Why

- A round trip tests state across lost and regained desktop focus.

### What worked

- Beta changed from 100 to 110. Alpha remained 41 until it received Enter, then changed to 42. The script checked document identity, argv and raw dependencies. The host hash began `dfa43ee3`.

### What didn't work

- HMP `sendkey ctrl-q` emitted no `duo exit` and no exit report. `sendkey ret` then advanced Beta from 110 to 120. The earlier `setGeometry` requests produced overlapping 464 by 480 views.

### What I learned

- `event_filter/default` and `window_layouter.config` handled Meta+Tab. The generic placement rule permits any position. Qt's requested screen position did not determine placement.

### What was tricky to build

- I added a Qt event filter for the key press with a deferred view close. The second build gives the layouter two prefix assignments ahead of the default rule.

### What warrants a second pair of eyes

- Check the placement of both windows and the actual exit report before drawing conclusions about shutdown.

### What should be done in the future

- Reboot both images and test the revised event path.

### Code review instructions

- Compare frames 05 through 07 under `sources/screenshots/initial-hw-*`. The successful link of QShortcut in the previous step did not predict delivery.

### Technical details

- Moved the initial disk images to names ending in `.initial` before rebuilding. The open snapshot backing files remain intact. The two application charges were each approximately 1.19 GiB near first input on base-hw.
## Step 4: Separate a closed widget from a terminated child

The second base-hw run placed the counters side by side. After Ctrl+Q closed Beta, Alpha advanced from 42 to 43. A subsequent fault left Beta present in the runtime.

![Both clients](../sources/screenshots/hw-05-return.png)

![Alpha responds after Beta disappears](../sources/screenshots/hw-07-survivor.png)

### Prompt Context

**User prompt** — See [Step 1](#step-1-design-and-deliver-the-intern-guide).

**Assistant interpretation** — Implement the two-component experiment proposed after GENODE-002 and keep the design and evidence together.

**Inferred user intent** — Teach a new contributor how to reproduce and assess the lab.

**Commit (code)** — Layout `11bc1aa`, new host under test.

### What I did

- Copied the standard WM option with only its fixed layouter package changed. Reused the standard runtime and generated prefix rules at x=24 and x=536. Moved Ctrl+Q to a Qt application event filter and deferred close with QTimer.

### Why

- The layouter controls geometry. The filter sees the key before the target handles it. The standard option has no parameter for changing just its package.

### What worked

- The revised image contained the two rules. HMP `sendkey ctrl-q` produced `duo exit "beta" 0` from the event loop.

### What didn't work

- The next messages were `Warning: 48 dangling allocations at allocator destruction time` and `Error: illegal READ at address 0x40023e380 by pager_object: pd='init -> runtime -> html_beta' thread='ep' ip=0x4c6a8`. Beta remained at 1268994048 bytes and 214 capabilities.

### What I learned

- The event loop return precedes destruction. Genode libc exit.cc invokes atexit handlers even in _exit. The loader runs binary destructors in genode_exit. I did not isolate the individual destructor.

### What was tricky to build

- I disabled QT6_COMPONENT_LIB_SO and supplied a local Libc::Component::construct using qpa_init and populate_args_and_env to pass the parent to the application. The counter requests Parent::exit after the event loop. Runtime init closes sessions in repos/os/src/lib/sandbox/child.h.

### What warrants a second pair of eyes

- This intentionally skips destructors for disposable counters. Do not apply it to applications with unsaved data. Single-window mode retains libc exit.

### What should be done in the future

- Compare both kernels before and after shutdown.

### Code review instructions

- Read entry.cc, main.cpp and target.mk. Check readelf -Ws for the Libc construct symbol.

### Technical details

- Successive `./repos/gems/experiments/html_window/build duo` probes reported `undefined reference to Libc::Component::construct(Libc::Env&)` during CMake's trivial link, `fatal error: util/meta.h: No such file or directory` and undefined Genode::Node symbols. Selected static try-compile, declared base/2026-10-22 and linked ld.lib.so. The fourth probe linked. Renamed the second images with suffix .qtclose before rebuilding.
## Step 5: Verify shutdown and measure the two clients on base-hw

The final base-hw guest completed a full focus cycle and two successful parent-confirmed exits. I also tested a negative case against the previous faulting guest log. The matching seL4 disk passed the binary comparison, but its first boot stopped making read progress.

![Both counters, ready](../sources/screenshots/hw-final-01-ready.png)

![Focus returned to Alpha](../sources/screenshots/hw-final-05-return.png)

![Beta survived and reached 120](../sources/screenshots/hw-final-07-survivor.png)

### Prompt Context

**User prompt** — See [Step 1](#step-1-design-and-deliver-the-intern-guide).

**Assistant interpretation** — Implement the two-component experiment proposed after GENODE-002 and keep the design and evidence together.

**Inferred user intent** — Teach a new contributor how to reproduce and assess the lab.

**Commit (code)** — Genode `fbd6d92` over `11bc1aa`.

### What I did

- Rebuilt the duo profile. Matched 174 files from both disks, checked each document and config and confirmed the layouter rules. Exercised the final host under KVM with QEMU snapshot disks, 8192 MiB and two vCPUs.

### Why

- A clean application log was insufficient after Step 4. I checked the parent and captured the client regions separately.

### What worked

- Alpha went 41 to 42. Meta+Tab gave Beta the next Enter, moving 100 to 110. After switching back and closing Alpha, Beta reached 120. Runtime init recorded each exit value as zero. Immediately before the first close each child used 1279610880 bytes and 238 caps.

### What didn't work

- `python3 scripts/03-check-lifecycle.py sources/duo2-hw.log` rejected the old trace at `fault on line 459`. The final base-hw guest warned `depot_rom failed to return session RAM quota (5334)` and `(6K)`. On seL4 I observed `Error: _alloc_and_map failed, seL4_*_Page*_Map()` near the filesystem flush warnings. HMP `info blockstats` showed 330863616 bytes and 6874 read operations at flush counts 49, 56 and 58. I stopped this guest and started another snapshot of the same verified disk.

### What I learned

- A shared depot charge of 519864320 bytes remained when only Beta was live. Each client has a large separate PD charge. These observations cannot determine unique physical memory usage.

### What was tricky to build

- The pixel test uses the two requested 464 by 480 document rectangles. Title bar focus changes are outside these rectangles. The first Enter changed 1500 pixels in Alpha and none in Beta. The next changed 2169 in Beta and none in Alpha.

### What warrants a second pair of eyes

- The entry point supplies the normal Qt helpers itself so it can retain the parent reference. The initial close fault remains unresolved in normal Qt teardown. Returning from the event loop and exiting the child are separate operations.

### What should be done in the future

- Complete seL4 input and exit tests, investigate mapping failures separately.

### Code review instructions

- Run `python3 scripts/04-check-frames.py hw` and `python3 scripts/03-check-lifecycle.py sources/hw-events.txt` in this ticket. The numeric prefixes in the event extract retain the full serial log's line numbers.

### Technical details

- The control and updated WebEngine core hash are the same, beginning 4979cc94. The new host begins 48b3274c. The final disks are identified by `sources/disk-checks.txt`. The first and second seL4 development VMs were interrupted for revisions before final input validation.
## Step 6: Measure the successful seL4 run and record the failed configurations

The one-vCPU seL4 run displayed both documents, switched focus and confirmed both exits. The first keyboard cycle included an extra addition. I preserved it and ran the sequence again with explicit key holds. The same image had failed in three other trials.

![Both initial documents](../sources/screenshots/sel4-default-01-ready.png)

![Only Beta responded in the smaller guest](../sources/screenshots/sel4-final-6g-beta-enter.png)

![Both documents after the second cycle](../sources/screenshots/sel4-final-05-return.png)

![Alpha continued after Beta exited](../sources/screenshots/sel4-final-07-survivor.png)

### Prompt Context

**User prompt** — See [Step 1](#step-1-design-and-deliver-the-intern-guide).

**Assistant interpretation** — Implement the two-component experiment proposed after GENODE-002 and keep the design and evidence together.

**Inferred user intent** — Teach a new contributor how to reproduce and assess the lab.

**Commit (code)** — Genode `fbd6d92`, base-hw evidence `09c4a1a`. Launcher change and final evidence in this checkpoint.

### What I did

- Tested the same disk with two CPUs and 8192 MiB twice, two CPUs and 6144 MiB once, then one CPU and 8192 MiB. The ticket launcher now uses the successful settings. Checked screenshots and supervisor messages on each side of both closes.

### Why

- Varying memory and virtual CPU count separately tested two controls without a new build. These individual samples establish feasibility only.

### What worked

- The one-vCPU run loaded Alpha and Beta. With `sendkey ret 20`, Beta reached 120, Alpha reached 44 and Alpha survived to reach 45 after Beta closed. Runtime init confirmed both exits with zero status. The second focus cycle passed the pixel checks. `OK: uploaded GENODE-003 Lab results and implementation corrections.pdf -> /ai/2026/12/17/GENODE-003`.

### What didn't work

- The second two-vCPU 8192 MiB test repeated `_alloc_and_map failed, seL4_*_Page*_Map()` at 330851328 bytes read. In the smaller guest Alpha reported `21 dangling allocations at allocator destruction time` and `illegal READ at address 0x400eab4e8`. Beta still incremented from 100 to 110 and exited. In the successful guest one plain `sendkey ret` changed Alpha from 41 to 43. A 20 ms hold produced one update in each subsequent trial. This does not identify the cause.

### What I learned

- On seL4 the last pre-close PD samples showed 1256673280 bytes and 761 capabilities for Alpha and 1256824832 bytes and 798 capabilities for Beta. These differ from the nominal 2 GiB grants.

### What was tricky to build

- The starting focus differed between boots. Preserving the default trace and reusing its last frame as the explicit-hold baseline allowed a repeat test without claiming a fresh boot.

### What warrants a second pair of eyes

- Serial warnings included `invalid signal-context capability` and `depot_rom failed to return session RAM quota (6K)`. A zero exit does not prove complete reclamation or resolve the earlier boot problems.

### What should be done in the future

- Investigate the failed mapping with guest kernel instrumentation. Recheck the first Enter anomaly under a controlled input trace.

### Code review instructions

- Replay the commands in README.md. The lifecycle checker passed on the complete local log and the curated event excerpt. Compare the client rectangles and read the numbers in frames 01–08.

### Technical details

- Final seL4 disk `634ce016…`. Original input images use sel4-default. The measured second cycle uses sel4-final. All lab VMs were stopped via the monitor. The published PDFs are cloud deliveries, with device sync unverified.

## Step 7: Measure the dependency on Qt and follow the large allocation into libc

I reopened the evidence from the completed two-window run for a publication follow-up. Two different questions mattered. Can the retained Chromium checkout supply a different embedder? What does the guest actually allocate before the first input arrives? I added a read-only audit and kept short excerpts of the failure cases so a reader can check both questions without booting the VM.

### Prompt Context

**User prompts (verbatim)**

> so how can we do it without qt?

> write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Use the completed two-client run as a baseline and test the assumptions behind a Qt-free design before publishing it.

**Inferred user intent** — Distinguish the cost and responsibilities of Qt from those of Chromium and Genode.

**Commit (code)** — Genode `fbd6d925b86900954e22a923b847aeef0bde3afd` is unchanged. The audit and evidence are in this diary commit.

### What I did

- Ran the two lifecycle checks on the complete final logs and again on the tracked excerpts. Replayed both frame sequences. Probed Ninja 1.11.1, readelf and objdump, then ran `scripts/05-audit-qt.py` from the source checkout in tmux. Collected the selected diagnostic lines with Python splitlines numbering and removed terminal colors.

### Why

- The GN setting `use_qt=false` alone cannot answer whether the binaries need Qt. A source inventory alone cannot answer whether an executable can build.

### What worked

- The two final sessions passed both checks. The host lists 14 Qt libraries among 22 direct dependencies. The core lists 10 among 17. All 39 named source inputs below `headless/` were present in this graph. The compiled pool initialization passes the same 512 MiB value for both size and alignment.

### What didn't work

- Both Ninja dry runs returned 1. Content Shell first needed `cc/test/animation_test_common.cc` and lacks 19 of 32 named shell sources. Headless first needed `components/policy/resources/policy_templates.py`. I had initially looked under the lab publisher for the engine. Its real publisher is `cproc`.

### What I learned

- `TOOLKIT_QT` follows `is_qtwebengine`. The allocator's Genode trim path skips both releases. The anonymous mmap implementation uses the configured alignment and clears the requested range. A port that keeps PartitionAlloc can retain this cost.

### What was tricky to build

- GN can describe a target that the archive cannot build. The inventory only follows named source paths in the selected subtree. The allocation evidence shows the compiled call and matching warnings, without a runtime stack trace or a per-allocation PD delta.

### What warrants a second pair of eyes

- Check the ABI argument registers in `partition_address_space.o` and the distinction between configured alignment and requested pool alignment. Do not infer private resident memory from PD samples.

### What should be done in the future

- Regenerate a separate graph for a Genode Headless target, restore its missing inputs at matching revisions and measure allocation deltas independently of the UI change.

### Code review instructions

- Review `sources/qt-audit.txt` against `scripts/05-audit-qt.py`. Compare `sources/startup-and-exit.txt` with the successful parent records. The local build and serial logs are not required for replay of the tracked frame tests.

### Technical details

- `0x20000000 + 0x20000000 - 0x1000 = 1073737728`. The generated allocator header has `GLUE_CORE_POOLS=1`. Both diagnostics were read from the existing source build. No shell was compiled in this step.

## Step 8: Publish the illustrated report and verify both copies

I wrote the full report in the ticket and published [Two HTML windows on seL4 and the path to Chromium without Qt](https://github.com/go-go-golems/go-go-parc/blob/main/Research/2026/12/17/ARTICLE%20-%20Two%20HTML%20windows%20on%20seL4%20and%20the%20path%20to%20Chromium%20without%20Qt.md) in go-go-parc. It starts with the intermediate teardown fault. The reader can compare the apparently successful screenshot with the parent’s accounting before moving on to the working guest, the allocation investigation and the proposed native client.

### Prompt Context

**User prompts (verbatim)**

> so how can we do it without qt?

> write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Publish the measured project result and explain a concrete way to remove the remaining Qt runtime.

**Inferred user intent** — Make the report useful to a new developer who needs to reproduce the measurements or plan the next port.

**Commit (code)** — `829016a` records the audit. `c8def27` records the project article. Vault main was pushed and verified at `493dc1f8a9a4ee920706d4961da98fd4fb2595b9`.

### What I did

- Wrote the article with three architecture diagrams, nine guest frames, a numeric trace of changed pixels, source links, a memory derivation and pseudocode for the proposed host. Synced vault main first, checked paths before staging and limited the vault commit to the new article and its nine assets.

### Why

- The false success on base-hw and the extra increment in the default seL4 sequence both change the acceptance criteria. A proposed port should reproduce the independent observations, including the supervisor’s report.

### What worked

- Checked 42 repository links at their pinned revisions with git cat-file. Verified the image dimensions and table widths, parsed YAML, checked both earlier note targets, ran docmgr doctor and compared git ls-remote with the pushed vault HEAD. Read the committed note and images back from origin/main. Its body matched the report after replacing image paths and all nine images were byte-identical.

### What didn't work

- The first cross-link check found no matching note for either bare title. Both files have an ARTICLE prefix. I changed the links to refer to those exact filenames with the shorter titles as visible text. A first attempt to release the two audit tmux panes used a session-only target syntax. Using their pane names showed both probes had finished and released them.

### What I learned

- The port’s BeginFrame method is internal to the checked-out Chromium implementation. A submitted frame can still lack a readable surface. The public page builder and the private frame method have different roles in the proposed application.

### What was tricky to build

- The old disk checker requires a Qt WebEngine file, so the new deployment needs its own executable and resource checks. A direct ELF count alone cannot establish that a component can start without Qt.

### What warrants a second pair of eyes

- The allocation argument is supported by the object and the serial warning. A per-allocation trace is still needed to quantify the PD cost. The proposed native path is uncompiled. No new guest boot or physical hardware test is claimed.

### What should be done in the future

- Regenerate the Headless graph in a separate output tree, restore its actual source closure and demonstrate one document, visible input and a parent-confirmed close before repeating the two-client trace.

### Code review instructions

- Read `design-doc/02-two-html-windows-on-sel4-and-the-path-to-chromium-without-qt.md` alongside the three serial evidence files and `sources/qt-audit.txt`. Review the changes in the two project commits before the vault commit.

### Technical details

- Vault path `${load('note3')}`. Images are local under `_assets/genode-003-*.png`. The earlier unrelated files in the vault were left alone. The previous reMarkable guide and results remain unchanged.
