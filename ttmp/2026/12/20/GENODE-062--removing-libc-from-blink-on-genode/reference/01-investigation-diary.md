---
Title: Investigation diary
Ticket: GENODE-062
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Image audit, native ROM and Timer control, design review and delivery records."
LastUpdated: 2026-12-20T16:16:45-05:00
WhatFor: "Trace the evidence, failures and decisions behind the guide."
WhenToUse: "Verify a measurement or repeat a stage of the study."
---

# Investigation diary

## Step 1. Separate the renderer from its libraries and its worker

The question concerns a local Blink port in Sculpt. I checked the actual manager and the deployed executable first. The name of the shipped C library and a stale comment disagreed with the path the component really takes.

The image showed why a one-line link edit cannot complete the task. I simulated removing each direct library edge. The most useful first result was a candidate for an independently testable link change. NSS had no matching consumer among the remaining UI objects.

### Prompt Context

**User prompt (verbatim, relayed by the parent agent)**

> Can you run a subagent that works out how to get rid of libc and go straight to genode primitives for blink? Create a new docmgr ticket, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.

**User follow-up (verbatim, relayed by the parent agent)**

> ok, and tell it we can obv do it incrementally / dependency per dependency.

**Assistant interpretation** — Develop the design and evidence for a gradual port. Identify a first change with a measurable result and a way to stop after each dependency.

**Inferred user intent** — Give an intern a practical path from this lab image to a renderer using Genode services directly, including the work outside the application wrapper.

### What I did

- Read `AGENTS.md` in the lab. Scoped writes to GENODE-062 on `main` at initial lab revision `0c00c5545309c5fa59e9ed388a8e004a31bfa5f8`. Genode source was `e9d3b36147b8a225de9b015bdb1a540d7165bd02`. GENODE-061 was active concurrently.
- Ran `docmgr status --summary-only` and checked the installed `docmgr milestone record --help`. Created GENODE-062 with topic `genode` and added the design document, diary and three work items. Used explicit ticket selectors, a scoped `docmgr doc relate --doc` and the `dependencies` milestone.
- Confirmed GNU readelf 2.42 could read wide dynamic symbols, dynamic relocations and program headers in the retained Blink ELF. Confirmed `sgdisk -i 3` reported first sector 24,576 and `debugfs -R` could read the original image without mounting it.
- Inspected the deployed manager, `notes.config`, component library routes and `tool/run/run` function `generate_boot_modules_asm`. Recovered the embedded loader from a named record in the decompressed boot ELF. Compared the manager’s code with `workspace/studio/fleet/policy.js` and `stage.py` in the source tree.
- Wrote `scripts/01-dependencies.py`. Ran `/usr/bin/python3 scripts/01-dependencies.py > sources/dependencies.txt` in this ticket. The script pins the image SHA-256, walks DT_NEEDED edges, keeps possible exporters separate from imports and counts matching dynamic relocations. It inspects the worker and packaged plugins separately.
- Sent the no-NSS hypothesis to the parent agent for a possible link and guest test in GENODE-061.

### Why

- Looking only at the makefile misses indirect dependencies. Looking only at libc’s exports counts functions the renderer never imports. Leaving out the loader also hides alternative definitions.
- The original image provides a stable input while other experiments recompile Chromium. I used no new browser build, no additional guest and no host environment values.

### What worked

- The UI and routed C library SHA-256 digests matched GENODE-061’s inventory. All 251 UI names also exported by that library have dynamic relocations, with 271 such entries, and 42 names beginning `pthread_`. Other objects contribute 73 additional names. Six names also have definitions in the loader or math library.
- The UI graph has eight objects. Deleting only the direct libc edge leaves all eight. Dropping the NSS edge in the model removes 34 names that only NSS imports from the libc export set. This is a graph result. No relink or guest observation enters that calculation.

### What didn't work

- `tmux display-message -p '#{version}'` initially reported `error connecting to /tmp/tmux-1000/default (Operation not permitted)`. Running the same check with approval for lab access returned `3.4`. I used scoped tmux jobs afterward.
- `/usr/bin/python3 -c 'from elftools.elf.elffile import ELFFile;print(ELFFile)'` reported `ModuleNotFoundError: No module named 'elftools'`. GNU readelf was present, so the audit needs no extra Python package.
- `ls -lh build/blink/window.map build/blink/out/obj/third_party/blink/genode/libdocument.a` reported `No such file or directory` for both candidates in the prepared checkout. I used the deployed ELFs for dependency evidence. Object-level attribution remains a link-map task.

### What I learned

- A ROM label is a service request, not a filename chosen by the application. Fleet rewrites the requested C library label before branching on `ui`, so both children use the slab build. The original worker-only staging comment no longer describes this policy.
- A shared object can be listed in DT_NEEDED even when no other retained object names one of its exports. Constructors and dynamic lookup still require a real execution test.

### What was tricky to build

- The loader lives in the boot image. For this hash the core ELF starts at `0x3d000`. The record at `0x16e1d8` holds a virtual pointer to the name, a virtual pointer to the bytes and a length. I translated both pointers through the embedded core’s PT_LOAD records and checked the name and ELF. The loader file starts at `0x106e000`. These offsets apply only to the recorded hash.
- The first surface count intersected names. The revised table retains binding, type and relocation multiplicity, and identifies alternate definitions. An intersection cannot resolve provider selection or prove execution.

### What warrants a second pair of eyes

- Review the manager route, alternate C symbols and constructor and plugin caveats before dropping a dependency. Verify the one-edge model in `analyze` uses the unchanged objects for every row.

### What should be done in the future

- Use the original source revision and a saved map to identify retained objects behind each remaining dependency. Validate progressively with the workloads listed in the design.

### Code review instructions

- Read `boot_loader`, `Module`, `closure` and `analyze` in `scripts/01-dependencies.py`. Compare its output against `sources/dependencies.txt` on the retained disk. Run `scripts/03-replay.py` using Python 3 for the no-disk checks.

### Technical details

- The input is the x86-64 base-hw image `mem62.img` retained under GENODE-060, not the seL4 reference or the packaged Qt browser. The local Blink executable is from the lab’s source build. The supporting libraries are the recorded depot binaries, with a patched source-built libc routed for Fleet. See the first section of `sources/dependencies.txt` for paths, versions and hashes.
- GNU readelf uses `-W --dyn-syms`, `-Wd`, `-WDr` and `-Wl`. The script collapses version suffixes for possible-name comparisons, excludes hidden and local names and checks the fixed input hash before using pinned boot offsets.

## Step 2. Exercise the native entrypoint with the real Tasks routes

I built a tiny Genode component against the prepared base and Timer APIs. The parent agent put it into the Tasks UI slot in a disposable image while keeping the actual Atlas shell and JavaScript worker. The control reached a timer callback with five ROM attachments and no libc dependency.

The most useful observation concerned the data interface. The six-byte role came back in a 4,096-byte attachment. Binary resources need authoritatively supplied lengths. This difference is invisible to the current application because it reads regular files through libc.

### Prompt Context

**User prompt** — See Step 1, including the incremental migration follow-up.

**Assistant interpretation** — Test the smallest meaningful direct Genode path separately from the renderer.

**Inferred user intent** — Let an intern reproduce a working starting point before editing Chromium.

### What I did

- Checked `repos/base/src/test/timer_rate/main.cc`, the installed `base/2026-10-22` and `timer_session/2026-08-24` headers, the `so/2020-05-17` API and `tool/depot/mk/build_bin_archive`. The cross compiler reported GCC 14.2.0.
- Wrote `scripts/probe/` and `scripts/02-probe.sh`. From the prepared Genode tree I ran `bash <ticket>/scripts/02-probe.sh --retain` under tmux. All outputs used a private depot under this ticket. The script checked the sole DT_NEEDED entry and removed the temporary build.
- Shared the retained binary hash with the parent agent. Its GENODE-061 harness used `scripts/02-run.py --series nativea --native-control <ELF> A1` from the Genode root. The disposable change added the control ROM, changed Fleet’s runtime content and selected the control only for its UI. The guest ran with two virtual CPUs and 12,288 MiB on KVM. Atlas still used Blink. No web browser was exercised.
- Captured the five matching serial lines, parent report, inputs and file hashes under `sources/native*`. The serial excerpt normalizes CRLF to LF. The series record shortens the local control path to its basename. `sources/probe.txt` contains the revision, compiler, ELF inspection and digest of the actually booted binary.
- Ran `/usr/bin/python3 scripts/03-replay.py`. It confirms the same Tasks package in the control and the startup trace, cross-checks the guest observations, recomputes the startup deltas from GENODE-061 JSON and validates the committed symbol rows.

### Why

- Simply describing `Component::construct` leaves the control flow untested. A base-only program can establish the platform contract without introducing a new wrapper API, touching the source tree or waiting on a Chromium build.

### What worked

- The deployed control SHA-256 was `25318a97a5cef92c9be8a5337eb390ecf274667eddc04a7fe3f45693242a4a67`. DT_NEEDED contains only `ld.lib.so`. Four PD samples reported 421,888 bytes. Capability counts were 13, 13, 17 and 16. The parent independently reported 412 KiB and 16 capabilities for `tasks_ui`. See `sources/native-serial.txt` and `sources/native.report`.
- The blank and Tasks Blink runs had 6,582,272 bytes at the earlier startup marker, with 532,480 and 544,768 bytes added before the libc marker. The JSON shows two and four stack requests respectively of 1,032,192 bytes. These traces used an instrumented C library. Requested stack sizes are not a second measurement of PD memory.

### What didn't work

- A second clean probe build linked successfully. The shell check `test "$(sha256sum < sources/local/native62)" = "$(tail -1 sources/probe.txt)"` returned status 1 without a diagnostic. The second SHA-256 was `442eff609c9b988c48c58486703d2fc5be763db5628c9ff1048c9f24b171d2af`. The first retained ELF and the guest record agree. I regenerated the compact evidence from the tested first ELF. The second binary had already been discarded by the normal temporary-depot cleanup, so the byte difference is unexplained. No byte-reproducibility claim follows. The parent relayed a pause on further local compilation. No build was started afterward.

### What I learned

- The small control still uses C++ guard, unwinding and destructor support from the Genode runtime. Its undefined names alone cannot diagnose a libc dependency. The component performs no GUI allocation or rendering, so its measured size does not predict savings in Blink.

### What was tricky to build

- The shell and UI normally share one executable. Replacing it globally would break the test harness itself. The parent scoped the binary selection to the Fleet UI. The control keeps the ROMs, connection and signal handler alive after construction and arms only once, at the existing Studio cadence.

### What warrants a second pair of eyes

- Check the lifetime of mapped resources through timer delivery, the exact input lengths used by a future pack reader, and the separate worker row in the parent report. The test opens resource ROMs and reads the role. It does not parse ICU data or paint a page.

### What should be done in the future

- Build the paired assets test and exercise the full renderer after each change. Compare the ELF properties and guest behavior for each build. Byte-stability investigation is separate from the service-port question.

### Code review instructions

- Start with `scripts/probe/src/app/native62/main.cc` and `scripts/02-probe.sh`. Check the `--native-control` branch of GENODE-061’s `scripts/02-run.py`. Compare `/usr/bin/python3 scripts/03-replay.py` to `sources/replay.txt` from this ticket.

### Technical details

- The smoke component runs `env.exec_static_constructors()`, binds `role`, `index.html`, `icudtl.dat` and two resource packs, then schedules the callback. It contains no Blink, JavaScript engine or UI adapter. All C++ code and scripts live under the ticket.
- Before the study, `df -h .` showed 141 GiB available and `du -sh` showed 52 KiB for the new ticket. The private extraction and temporary build directories cleaned themselves after use. Removing the tested ELF and its identical comparison copy reduced `sources/local` from 92 KiB to 4 KiB. The shared volume then reported 140 GiB available during concurrent lab work. No original disk, launcher, overlay chain, depot source or other worktree was changed by this ticket.

## Step 3. Plan a separate change for each dependency

The previous commit `98369374e19b3345e88940c960e17ec86860a274` preserved the deployed audit and the guest control. I used that baseline to trace the two parts of the proposed first implementation, an isolated application link and a direct read of the resource packs. One is a graph hypothesis. The other has working host and component experiments.

I organized the guide around preserving a functioning application after every change. The largest uncertainty is the C++ standard library. A native thread can still be unsafe if any function it runs assumes a pthread exists. The guide begins the C++ experiment early and keeps the original thread factory until all of a thread’s clients are ready.

### Prompt Context

**User prompt** — See Step 1 for the original request and the explicit instruction to proceed dependency by dependency.

**Assistant interpretation** — Give each change a caller, implementation site, test, and reason for its position. Cover both service removal and the remaining C runtime.

**Inferred user intent** — A new intern should be able to explain a Tasks repaint and choose a useful, measurable first change without replacing the browser.

### What I did

- Traced `Component::construct`, `Libc::Component::construct`, both GUI entry roles, the Report protocol and its libc context, the local document and generated GN build. Checked base, Timer, ROM, thread, page, timeout, ICU, Skia, standard library, math and resource bundle sources against the printed APIs.
- Wrote `scripts/04-rom-data.py`. From the prepared Genode root I ran `/usr/bin/python3 -B <ticket>/scripts/04-rom-data.py > <ticket>/sources/rom-data.txt` under tmux. It reread the pinned disk and used the prepared Chromium tree’s own GRIT parser. No build or guest was needed.
- Extended `scripts/03-replay.py` to cross-check payload sizes, mapping extents, the role byte count, resource IDs and aliases. Recorded the output and checked a repeat with `diff -u`.
- Completed the draft, read through the guide, took review notes and revised it. The GENODE-061 investigator checked the startup comparison, roles, pack overloads, memory mapping, thread and timeout code. I checked these sources directly too. I added the experimental commands and explicit limits, clarified the startup owner and thread ordering, defined unfamiliar terms, and reconciled the pseudocode and diagnostics with the implementation under test.
- Ran `docmgr milestone record --ticket GENODE-062` for operation `guide-reviewed` with and without `--dry-run`. Task `rdux` is complete. Ran `docmgr doctor --ticket GENODE-062 --stale-after 30`. It reported `All checks passed`.

### Why

- The role is the smallest asset. Step 2 already reached it from a real native component. The packs test the next missing contract, handing borrowed bytes to a retained Chromium consumer in both Atlas and the application.
- The current code maps read-only files with `MAP_SHARED`. The depot’s `Libc::Fs::mmap` retains a second VFS handle and calls `_vfs.dataspace`. Direct attachment can remove that dependency yet save little private RAM. Only a paired renderer trial can measure the effect.

### What worked

- For the five ROM labels the guest’s attachment extents were all larger than the on-disk files. Both packs and ICU had their first zero byte at offset one. The unpadded packs were 231,280 and 4,279 bytes, compared with 233,472 and 8,192 mapped bytes. Both host parses returned identical resource values before and after simulated padding. There were 42 resource IDs and 173 locale IDs including 10 aliases.
- GENODE-061 commit `35b6eaa` includes `scripts/packs.patch` and the reported test inputs. The parent investigator confirmed compilation of the affected document object. The `scripts/20-packs.py` checked the generated English reset label and tested the two configurations with `tool/hid check`. I read the patch and the positive and negative test commands. The work is isolated from the production build.

### What didn't work

- A successful host parse could not distinguish padded and original payloads. The C++ reader bounds offsets against the length supplied, so accepting padded lengths would change the range considered valid. The design uses exact lengths from trusted staging.
- Neither an actual no-NSS guest comparison nor the complete resource-pack renderer run was available for the review. The guide identifies the guest and link checks as work to perform. The parent’s full build resumed after the pause. I did not launch another build.

### What I learned

- A standard library’s transitive dependencies matter even after the window no longer directly requests them. The proposed thread switch depends on an earlier experiment with the selected C++ runtime. Removing libc’s own startup belongs last.
- The existing code already supplies native PartitionAlloc and V8 page owners. They do not own every remaining `mmap` or heap call.

### What was tricky to build

- The proposed timed wait must publish the waiter before releasing its mutex and retire the timeout outside the queue lock. Genode’s timeout handler lock is held through callbacks. Early delivery also needs a deadline check. These are reviewed design requirements, not an implemented synchronization primitive.
- The same Blink ROM backs two different entry roles. Fleet’s Tasks configuration cannot stand in for the desktop shell’s. The proposed negative case changes only Tasks.

### What warrants a second pair of eyes

- Verify real client behavior behind the remaining names with the linker map. Check the nominally unused NSS library for initialization work and dynamic requests. Check that no worker loses its route when the UI’s policies change.

### What should be done in the future

- Run the stock and no-NSS comparison, then the stock and native-packs comparison. Keep these separate so each result has one changed dependency. Exercise both roles and an excessive size.

### Code review instructions

- Start at sections 1–3 of the design, then compare sections 5–6 with GENODE-061’s `scripts/14-variant.py`, `scripts/02-run.py` and `scripts/packs.patch`. Use `/usr/bin/python3 scripts/05-check-guide.py` to check the links and example syntax. This check does not execute any proposed build or guest.

### Technical details

- The prepared source revision remained `e9d3b36147b8a225de9b015bdb1a540d7165bd02`. The host reader lived under `build/blink/tree/tools/grit`. Python bytecode generation was disabled and all temporary files stayed under the ticket. `sources/local` was empty after verification. The shared volume still showed 140 GiB free.

## Step 4. Validate the ticket and deliver the intern guide

The reviewed guide and replay are in commit `82d5ebd9d68fef117a8dbcb00f01807c1985fe0d`. I froze that document for delivery, leaving the diary, lab evidence and scripts in the ticket.

The upload client returned a clear receipt for the requested directory. This confirms cloud delivery. I did not check the physical reader.

### Prompt Context

**User prompt** — See Step 1, especially the request to store the result in the ticket and upload it to reMarkable.

**Assistant interpretation** — Deliver one readable guide, retain the reproduction material in the lab, and verify the upload acknowledgement.

**Inferred user intent** — Read the design independently on the tablet and use the ticket when implementing it.

### What I did

- Ran `/usr/bin/python3 scripts/05-check-guide.py`, `/usr/bin/python3 scripts/03-replay.py | diff -u sources/replay.txt -` and `git diff --check` in the ticket. Inspected the changes and committed only explicit ticket paths with `git commit --only`.
- Ran the command below once in tmux from the GENODE-062 directory. The guide was the sole input. The upload process exited with status 0.
- Used operation `delivered` for the final docmgr milestone and task `47xn`. The user requested a design. Any implementation still to come is separate from these deliverables.

### Why

- The guide includes the API references, diagrams, pseudocode and tests. Adding the working diary, raw symbol listings or build scripts to the reading copy would obscure that sequence.

### What worked

- The checks parsed four Python files and the shell examples, found 13 numbered sections, 16 code or diagram blocks and 36 relative links. The longest line in a block was 66 characters. The offline replay matched the committed transcript.
- The client returned the following receipt.

```text
OK: uploaded GENODE 062 Removing libc from Blink on Genode.pdf -> /ai/2026/12/20/GENODE-062
```

### What didn't work

- No delivery error occurred. No overwrite, second upload, authentication change or separate cloud listing was needed.

### What I learned

- The guide can be read independently, while the offline evidence replay uses the adjacent GENODE-061 startup observations. A fresh checkout needs both tickets to run those checks.

### What was tricky to build

- Some commands and test files are owned by a parallel investigation. I checked that GENODE-061 commit `35b6eaa` included the pack trial before committing the guide’s links. Each ticket was staged and committed independently.

### What warrants a second pair of eyes

- Results in the guide describe the review date. Check the current GENODE-061 experiments before treating an originally proposed run as completed.

### What should be done in the future

- Use the paired renderer trials to determine the real memory and behavioral consequences of the first two changes. The native control remains a platform test.

### Code review instructions

- Compare the file in the command below with commit `82d5ebd`. The SHA-256 of the input Markdown was `25c96c23d521976aa6477b7cf09f78a3a70c166c2c8daab28380111627619964`. Repeating an upload is unnecessary to validate that file.

### Technical details

```sh
remarquee upload bundle design-doc/01-how-to-run-blink-on-genode-primitives-without-libc.md --name 'GENODE 062 Removing libc from Blink on Genode' --remote-dir '/ai/2026/12/20/GENODE-062' --toc-depth 2 --non-interactive 2>&1
```

I checked that the on-disk Markdown still matched the delivered digest, and that `git cat-file -e` resolved each linked artifact in revision `82d5ebd`. The final `docmgr doctor --ticket GENODE-062 --stale-after 30` reported `All checks passed` after all three tasks were checked. The upload log’s acknowledgement matched the diary exactly. I deleted the duplicated log, which returned `sources/local` from 8 KiB to an empty 4 KiB directory, and closed only the completed GENODE-062 tmux sessions. The shared disk still showed 140 GiB free.

## Step 5: Check the first two dependency changes in running guests

After delivery of the design, the GENODE-061 experiments completed the two proposed local renderer trials. These results extend the earlier guide with startup, task updates and zoom behavior.

### Prompt Context

**User prompts** — See Step 3. The user requested a dependency-by-dependency path.

**Assistant interpretation** — Link the exact guest results to the dependency plan.

**Inferred user intent** — Keep the design and implementation evidence distinguishable and easy to find.

**Commit (code)** — `dccac63` and `0ed64da` in the lab repository for the guest evidence and comparison script.

### What I did

- Checked ELF dependencies for `stock61`, `nonss61` and `packs61` with `readelf -dW`. Replayed the saved measurements and full-screen tests. Added `reference/02-guest-results-for-nss-and-direct-rom-resource-access.md` and the exact program digests to this ticket.

### Why

- The native 412 KiB control cannot establish whether Chromium will start after a particular dependency cut.

### What worked

- The local Tasks document rendered, accepted the addition and passed four screen comparisons in each case. Removing the NSS link saved 356 KiB at the edited state. Both native resource buffers reached Chromium and the English resource lookup succeeded.

### What didn't work

- Direct pack access cost one additional 4 KiB page and one capability at the edited checkpoint. It removes file opens but cannot be credited as a RAM saving. The invalid declared resource length produced the expected child rejection.

### What I learned

- Direct dependencies decreased from six to five after removing the local NSS link. Both experimental programs retain libc, the C++ library and other imports.

### What was tricky to build

- The pack file lengths are smaller than the page-rounded span, so the owner must retain the original logical lengths and the attachments.

### What warrants a second pair of eyes

- Check that neither the network browser nor other package users have their resource routing changed. These programs were linked in a private worktree.

### What should be done in the future

- Consider the remaining runtime dependencies in the order set out in the guide. The full port has not been attempted in this ticket.

### Code review instructions

- From GENODE-061 run `python3 -B scripts/29-assess.py visual stockapp nonssapp packsapp`. From this ticket run `python3 -B scripts/03-replay.py`.

### Technical details

- The original guide remains the document delivered from `82d5ebd`. The addendum is a follow-up. `docmgr doctor --ticket GENODE-062 --stale-after 30` passed.
- After the postscript was committed as `4e5ec8b`, the reMarkable client confirmed `OK: uploaded GENODE 062 Guest results for NSS and ROM access.pdf -> /ai/2026/12/20/GENODE-062`. This receipt confirms the cloud transfer. I closed the scoped design ticket with `docmgr ticket close` and ran `docmgr doctor --ticket GENODE-062 --stale-after 30` again. All checks passed.
