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
