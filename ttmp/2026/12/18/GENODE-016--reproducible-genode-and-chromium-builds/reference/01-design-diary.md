---
Title: Design diary
Ticket: GENODE-016
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Recover the desktop from a fresh checkout and make incremental builds inspectable."
LastUpdated: 2026-12-18T16:12:00.362609046-05:00
WhatFor: ""
WhenToUse: ""
---

# Design diary

## Step 1: Rebuilding the desktop from pinned sources

A checkout that can reproduce the earlier application link must supply every referenced thin archive member. We can test independence by excluding the old output tree while retaining the pinned source archive.

### Prompt Context

**User prompt (verbatim)**

> ok, let's create and create the design docs for 016 - 018.
>
> Then I would like to add 019 - replace the window manager itself with a blink/chromium derived render process that can like "mount" other apps rendering as if they were iframes, so that we can specify window manager chrome and behavior just in normal html / css / js (see for example https://site.slop.yolo.scapegoat.dev/catalog/desktop/ )

**Assistant interpretation** — Recover the desktop from a fresh checkout and make incremental builds inspectable.

**Inferred user intent** — Give a new contributor a concrete starting point and testable completion criteria.

### Evidence and commits

- Reviewed the Genode source pinned at d5a3460 in the research repository at 0da14ab.
- Python 3 ran scripts/01-inputs.py against the tracked GENODE-015 inventory. It identified 8,372 indirect object paths and 9,739,081,232 bytes in addition to the direct inputs.
- The design, probe and result are versioned together.

### Noteworthy decisions or failures

The two target wrappers can rewrite one GN output with different flags. The design requires a shared configuration and a clean-link audit. No clean engine rebuild ran.

### Remaining requirements and next action

Start 89ca with the existing source manifests and the generated link inputs.

## Step 2: Build the isolated graph and resume compilation on the desktop

The previous browser result depended on an existing object tree. This run starts in a separate checkout and makes the old binary depot unavailable. The target compiler runs on the desktop while preprocessing and graph generation stay local.

### Prompt Context

**User prompt (verbatim)**

> ok

This followed the proposal to start GENODE-016 and test one native mount independently in GENODE-019.

**Additional user prompt (verbatim)**

> remember than you can use distcc on uu.local (or over tailscale), I don't know if we wrote it up or so

**Assistant interpretation** — Reuse the existing authenticated worker and make its invocation reproducible.

**Inferred user intent** — Keep the workstation responsive while validating an independent source build.

**Commit (code)** — `7f37dad`, `55bbd0e` and Genode `fe65bf6`

### What I did

- Found the GENODE-010 worker notes and confirmed the staged driver was still executable. Extracted the Genode source, five API archives, seven source additions and the upstream engine source distribution. Built GN from source. Populated a fresh npm cache and regenerated the overlay offline.
- Started the five-job remote graph under tmux. Reproduced the previous helper link failure, added a Genode-specific GN condition and regenerated. Saved the [runbook](02-building-chromium-with-distcc-on-uu-local.md), input hashes and patch.

### Why

- The previous browser link included 4,345 direct objects and 1,104 thin archives. A successful relink with these files present could conceal dependence on the earlier build.

### What worked

- GN completed 200 bootstrap actions and generated 19,231 targets from 3,117 files. The first dry run contained 29,058 actions. Local and remote probe hashes matched. The clean graph froze zero prior target objects. The corrected graph reached Skia and Abseil.

### What didn't work

- `browser16a` failed with `dispatch: not found`. Running the graph generator on the host wrote a host-absolute executable path. Moved generation into `/work`.
- `browser16b` failed linking `chrome_crashpad_handler` with `cannot find crt0.o: No such file or directory`. The Linux data dependency in `headless/BUILD.gn` applied to the Genode target. Checked that regenerating without that edge removed it from `headless_non_renderer.ninja`.
- docmgr indexed the expanded Chromium source tree for over a minute. I stopped the indexing attempt, moved the live directory by same-filesystem rename into `build/clean16` and left an ignored symlink in `sources/local`. Continued compile progress and a successful ticket update confirmed both paths.

### What I learned

- The SSH server from GENODE-010 still works. An authenticated master socket can serve distcc inside a separate network namespace. It carries the authority of the SSH account.

### What was tricky to build

- The initial source pin was `d5a3460`. Added the single tracked overlay and compared the resulting tree against `fe65bf6`. All 8,843 tracked entries and all 17 manifest digests passed. The final bootstrap now checks input digests first.

### What warrants a second pair of eyes

- Review scope of the Linux-helper condition and the derivative GN graph. The remote comparison uses a small function. It cannot establish byte equivalence of a complete Chromium build.

### What should be done in the future

- Complete the archive, keep its member tree, trace the native component link and inventory the remaining desktop inputs before closing 89ca. The run has not booted a new browser.

### Code review instructions

- Start with `scripts/02-bootstrap.sh` and `03-isolate.sh`. Read the original GENODE-010 dispatcher, then `05-browser.sh` and `06-check-source.py`. Check the saved patch with `git apply --check --reverse` in the pinned Genode checkout.

### Technical details

- `browser16c` runs under tmux. See `sources/local/browser16c.out` and `sources/local/planned.log`. Only the normalized [source check](../sources/source-check.txt) is committed. The worker is independent of the guest experiment.

## Step 3: Declare the Open Screen integer type dependency

The remote Chromium build progressed through 6,948 actions in the resumed graph before failing in a third-party header. The failure was reproducible in the graph while Atlas continued to use the older independent document archive.

### Prompt Context

See Step 2 for the desktop worker request.

**Assistant interpretation** — Keep the independent build moving alongside GENODE-019.

**Inferred user intent** — Maintain a recoverable source-only graph.

**Commit (code)** — Genode `00a8fc5`

### What I did

- Inspected the first diagnostic from `browser16c`, patched Open Screen in the overlay and resumed via the same distcc runner.

### Why

- The scoped enumeration uses int8_t. The compiler needs the declaring header even if another standard library implementation includes it indirectly.

### What worked

- `browser16d` regenerated the graph and continued with 21,818 planned actions. No SDK or installed vendor file was edited.

### What didn't work

- `bash "$s/05-browser.sh"` failed on `third_party/openscreen/src/platform/base/error.h:24:21: error: ‘int8_t’ was not declared in this scope`. Later Code member errors followed from the same line.

### What I learned

- The compiler diagnosed the missing `<cstdint>` declaration before the cascade of enum errors.

### What was tricky to build

- The checkout remains pinned at `fe65bf6` while the active branch also contains 019. Install just the explicit patch and verify its bytes in addition to the old tracked blobs.

### What warrants a second pair of eyes

- Review `scripts/openscreen.patch` against the new file at Genode `00a8fc5`. A full link still needs separate evidence.

### What should be done in the future

- Continue to monitor the clean build. A running Ninja job says nothing about final linker inputs.

### Code review instructions

- Check `02-bootstrap.sh`, `06-check-source.py` and the first failed command in `sources/local/browser16c.out`. The next log is `browser16d.out`.

### Technical details

- The build used the same SSH host, five-job dispatcher, private build root and graph generator as Step 2.

## Step 4: Resume the clean target with pthread locks

The clean build reached libphonenumber. Its fallback lock failed to compile under the Genode target toolchain.

### Prompt Context

**User prompt (verbatim)**

> ok

**Assistant interpretation** — Resume GENODE-016 with uu.local in parallel with GENODE-018.

**Inferred user intent** — Keep the full clean build independent from desktop development.

**Commit (code)** — Genode d41b44f

### What I did

- Selected I18N_PHONENUMBERS_HAVE_POSIX_THREAD for //genode:target and added the overlay to scripts/02-bootstrap.sh and scripts/06-check-source.py.

### Why

- Genode libc supplies pthreads. The host toolchain keeps its original flags.

### What worked

- patch --dry-run --fuzz=0 succeeded. configure.py --browser generated 19231 targets. All 8843 pinned entries matched. Both probe objects had the SHA-256 prefix e25e91972140.

### What didn't work

- browser16d stopped at the uninitialized const ThreadChecker in lock_unsafe.h.

### What I learned

- Inspect the target Ninja flags to confirm the pthread branch before checking the object.

### What was tricky to build

- The GN system uses Linux settings with a distinct Genode toolchain.

### What warrants a second pair of eyes

- Check other users of the public config.

### What should be done in the future

- Complete the remaining 14569 Ninja actions and validate packaging.

### Code review instructions

- Compare scripts/libphonenumber.patch to experiments/blink/patches/third_party/libphonenumber/BUILD.gn.patch.

### Technical details

- From sculpt-lab/source ran bash "$s/03-isolate.sh" python3 -B repos/gems/experiments/blink/configure.py --browser then bash "$s/05-browser.sh" under tmux browser16e with -j5. Log in sources/local/browser16e.out.

## Step 5: Supply the missing Chromium resources and standard headers

The isolated build reached the browser implementation. Three corrections were needed in the overlay.

### Prompt Context

See the continuing clean build request in step 4.

**Assistant interpretation** — Continue GENODE-016 while developing the service series.

**Inferred user intent** — Keep every clean build adjustment reproducible.

**Commit (code)** — Genode 9c2aa14, 3a6389d and 3ebb3ea

### What I did

- Adjusted the GRIT part, math header and optional header. Copied all three patches into scripts/ and added them to the bootstrap and source check.

### Why

- Qt's source package disabled a resource part used by the full browser. The other failures were missing C++ standard headers.

### What worked

- A zero-fuzz dry run succeeded for each patch. Generated IDR_LONG_PAGE_SERIALIZED_MODEL was 37171. browser16h progressed into content/browser.

### What didn't work

- Running 03-isolate.sh configure.py --browser then 05-browser.sh in browser16e failed with IDR_DISTILLER_JS was not declared. In browser16f frexp is not a member of std. In browser16g optional in namespace std does not name a template type.

### What I learned

- The original depot already includes the Distiller model and JavaScript files.

### What was tricky to build

- Preserve the isolated input revision and add overlays separately.

### What warrants a second pair of eyes

- Check the final resource pack at runtime.

### What should be done in the future

- Finish the isolated link and guest test.

### Code review instructions

- Inspect the three patches against the original depot paths.

### Technical details

- Logs are under sources/local/browser16{e,f,g,h}.out.

## Step 6: Resume the browser build through the component resource dependencies

The independent full browser compile passed the previously blocked objects. The notebook experiments continue to use the already linked standalone Blink archive.

### Prompt Context

See the continuing build request in step 4.

**Assistant interpretation** — Make the fixes part of the isolated source graph and leave the desktop compiling through distcc.

**Inferred user intent** — Make compiler failures reproducible from the tracked overlay.

**Commit (code)** — Genode 0bcd653, 9aa7c27, 54ff68a, 0c30e81 and 2cad207

### What I did

- Ran browser16h through browser16m. Added the UUID-first overload for heterogeneous unordered lookups, explicit integer and optional headers, and the missing download type and translation resources.

### Why

- libstdc++ instantiates the predicate with the lookup key as the first argument. Qt had commented out several GRIT parts while the full browser still referenced their IDs.

### What worked

- The isolated tree verifier accepted the patch copies. The compilation moved past the failing translation units into content and device code.

### What didn't work

- The first uuid_index.h patch failed patch --dry-run --fuzz=0 due to unbalanced context. Recut it around the final brace. The later IDR failures required restoring the GRIT entries for the existing files.

### What I learned

- The generated download_file_types.pb file existed. Its GRIT part was absent from the selected manifest.

### What was tricky to build

- Patch files are inputs to the source verification and need to agree with the bootstrap copy. Kept the resource edits together in scripts/distiller.patch.

### What warrants a second pair of eyes

- Check the generated resource identifiers and pack when this separate build links.

### What should be done in the future

- Continue the independent clean browser run. No completed clean browser link is claimed here.

### Code review instructions

- Review scripts/02-bootstrap.sh and 06-check-source.py together. Compare the script patches with genode/repos/gems/experiments/blink/patches/components.

### Technical details

- At the last sample browser16m was compiling device/fido objects. Ninja graph counts change after regeneration. Do not sum progress counts from different invocations.
