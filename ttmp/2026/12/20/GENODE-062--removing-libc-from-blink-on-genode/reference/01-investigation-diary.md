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
LastUpdated: 2026-12-20T15:45:55.332424457-05:00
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
