---
Title: Investigation diary
Ticket: GENODE-063
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Integration decisions, failed attempts, boot evidence, checks and publication."
LastUpdated: 2026-12-20T20:08:34.201264562-05:00
WhatFor: ""
WhenToUse: ""
---

# Investigation diary

## Step 1: Start a clean desktop build

The last experiment used a complete source build with per-trial replacements. The desktop that a developer builds in the fork still lacked those replacements. I started from the three renderer commits that were already on the fork and made a fresh build directory. The intent is to deliver the working source in one place, while keeping experimental controls and results in the research repository.

I tested that the same guest C++ compilation produced identical object bytes locally and through the SSH compiler on uu. This test was necessary before trusting the distributed graph. The host tools use the local compiler. The source tree is isolated from the colleague's checkout and the retained GENODE-061 image.

### Prompt Context

**User prompt (verbatim)**

> Implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> After each ticket  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Integrate GENODE-061 into the standard Genode desktop build and verify the resulting system. Record the source, inputs and test outcomes in both repositories.

**Inferred user intent** — A maintainable desktop that can be rebuilt from the Genode fork with fresh application code and without replaying a research ticket.

**Commit (code)** — Genode base e9d3b36147b8a225de9b015bdb1a540d7165bd02, renderer head 91b80bf873bac5b7e95640c324b464994a1028e9. Integration branch genode-063-desktop.

### What I did

- Created the worktree with `git worktree add -b genode-063-desktop ../g63 genode-061-startup`. Created GENODE-063, a diary, a design document and four tasks using docmgr. Prepared the worktree with the GENODE-060 `08-prepare.sh` helper against the existing checkout. Added two scripts to reuse the GENODE-010 distcc graph with the GENODE-061 SSH slot leases and a five-compiler host pool.

### Why

- A second checkout insulates both other developers and the installed depot from trial link outputs. Reusing the prior binary would hide missing GN inputs and stale patched objects.

### What worked

- The host exposed /dev/kvm. SSH to uu returned 32 processors. The pre-existing Genode compiler service on uu accepted the one-object test. The guest target probe printed “probe objects match”. The first dry run listed 21,193 Ninja actions, beginning from zero local objects in the new tree.

### What didn't work

- `ls -l /dev/kvm` inside the sandbox returned “No such file or directory”. Checking the authorized host showed the actual device. `python3 repos/gems/experiments/blink/configure.py --desktop` following a browser configuration encountered `FileExistsError: [Errno 17] File exists` at components/omnibox. Preserving the browser inputs with `--browser --desktop` restored the graph. I added a check for the existing private browser overlay and will retest the transition.

### What I learned

- Some upstream directories are symlinks in a small graph and real directories with individually linked children in a graph with browser inputs. Changing targets cannot undo that split by creating a new symlink over the directory.

### What was tricky to build

- GENODE-061 applied extra PA changes to an already patched header. An ordered desktop patch series must start at the immutable input on every configure. An empty desktop series still needs to restore the original Gin file on a control build.

### What warrants a second pair of eyes

- Review the selection of the GN profile and regeneration of individual files on a switch from browser to desktop or the reverse.

### What should be done in the future

- Verify the final program against its matching generated PAKs and a new Studio bundle. Compare the desktop and retained targets before advancing the main fork.

### Code review instructions

- Read `scripts/01-distributed.sh` and `02-limits.py`. They only change the scheduling of this lab run. Inspect the fork’s `repos/gems/experiments/blink/configure.py` for the actual engine changes.

### Technical details

- Session g63-engine2 runs `bash "$s/01-distributed.sh" "$src" 28` after configuration. The 28 dispatch slots fit the tested four groups of eight SSH leases on a 32-core host. The local preprocessing limit is five. Chromium, Blink and its V8 engine compile from the prepared Chromium sources. The SDK, OS libraries, host tools and prior deployment inputs come from the existing source depot.
