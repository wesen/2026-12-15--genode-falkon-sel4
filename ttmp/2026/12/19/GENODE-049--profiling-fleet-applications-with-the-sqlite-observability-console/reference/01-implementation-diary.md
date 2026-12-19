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
