---
Title: Source build investigation diary
Ticket: GENODE-002
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Source build commands, evidence and recovery steps."
LastUpdated: 2026-12-16T10:30:50.883076442-05:00
WhatFor: ""
WhenToUse: ""
---

# Source build investigation diary

## Step 1: Separate the build from the installed browser

GENODE-001 showed that the packaged browser ran. Its binary depot would invalidate a source experiment. I kept it as a control and started a new worktree.

At 15:35 UTC the first thirteen non-Qt archives had completed and the Qt host source was extracting. These are intermediate results.

### Prompt Context

**User prompt (verbatim)**

> /goal build the entire thing from source, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill). at the end,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
> Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Compile the guest executables and libraries, including Chromium inside QtWebEngine.

**Inferred user intent** — Determine which parts of a working browser system we can reproduce from source.

**Commit (code)** — `c0cc72e` is the starting revision.

### What I did

- Ran `git worktree add -b sculpt-source ../source HEAD`. Linked only source, API, package and raw data trees from the existing depot. Saved `build/roots` and the missing binary list in `sources/`.

### Why

- A successful image build can silently reuse a published binary. Starting with separate empty bin directories excludes that path.

### What worked

- `xargs ./tool/depot/dependencies <build/roots` identified 113 unique required target paths for the two images.

### What didn't work

- The installed `moc -v` printed 6.6.2. Started `./tool/tool_chain_qt6 build MAKE_JOBS=5` for 6.8.3.

### What I learned

- Each source archive declares API dependencies separately. This lets us compile the system while preparing Qt.

### What was tricky to build

- Kept the dated local seL4 source recipe and the upstream base-hw version separate. The toolchain and build utilities are host inputs.

### What warrants a second pair of eyes

- Check both publishers and the versions in `sources/closure`. Audit raw package contents separately.

### What should be done in the future

- Compare finished archives against this list before launching either guest.

### Code review instructions

- Inspect `tool/depot/mk/build_bin_archive` for staging and cleanup rules. Review local logs `system-source.log` and `qt-host.log`.

### Technical details

- `grep -vE "/(qt6_|falkon_qt6)" build/closure | xargs ./tool/depot/build -k -j6 CROSS_DEV_PREFIX=/home/manuel/code/others/sculpt-lab/source/build/utils/usr/local/genode/tool/25.05/bin/genode-x86-` selected 105 archives.
