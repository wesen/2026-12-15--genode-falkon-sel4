---
Title: Implementation diary
Ticket: GENODE-006
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Investigation, implementation and validation history."
LastUpdated: 2026-12-17T13:55:28.447435644-05:00
WhatFor: "Build the complete Blink controller closure without Qt and record its linked inputs"
WhenToUse: "When investigating a change or repeating an experiment."
---

# Implementation diary

Follow the [project request and initial evidence](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content) and [milestone design](../design-doc/01-from-blink-initialization-to-a-live-document.md). The ticket records implementation outcomes separately from the proposed design.

## Step 1: Generate and start the controller build

The existing standalone engine answered the question of whether V8 can run as a Genode component. I now need the document implementation and the code that initializes Blink. I established a build that uses the controller target, keeps the original V8 work reusable and leaves every file in the signed source archive untouched.

The new graph generated successfully and began compiling target objects. At this point the build had reached Skia. A library, a link and a guest test were all still pending.

### Prompt Context

**User prompt** — See [GENODE-005, Step 1](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/reference/01-implementation-diary.md#step-1-separate-graphical-javascript-services-and-web-content).

**Assistant interpretation** — Build real Blink and V8 into a graphical native program, with no Qt toolkit in the compilation or link.

**Inferred user intent** — Preserve the live JavaScript semantics of a graphical app while retaining the option to run truly headless services.

**Commit (code)** — `66f11f31d682a590be91497c0bf88e513630fe23` — Generate a Qt-free Blink controller build with the Genode cross toolchain.

### What I did

- Added `--prepare-only` to `native_html/build-v8.py` and guarded the extra Genode library headers in `gn/BUILD.gn`. Added `blink/configure.py`, `gn/args.gn`, `gn/engine.gn` and two exact GN patches. Started `python3 repos/gems/experiments/blink/configure.py` followed by `ninja -C build/blink/out -j6 -k30 third_party/blink/renderer/controller:controller icudtl.dat gen/third_party/blink/public/resources/blink_resources.pak gen/third_party/blink/public/strings/blink_strings_en-US.pak` in `tmux -L sculpt-lab` session `blink01`.

### Why

- The old controller archive is thin. A read-only intersection of the old link arguments and controller inputs found 2,678 objects and 945 archives, with two generated Qt factory references. More importantly, Qt conditionals alter virtual methods in Content. Rebuilding shares one consistent configuration with the later browser.

### What worked

- `patch --batch --fuzz=0 --dry-run` checked both changes. GN reported `Done. Made 19228 targets from 3115 files in 16186ms`. The controller rule had no TOOLKIT_QT definition. The first Ninja invocation planned 21,136 steps and compiled PartitionAlloc and Skia TUs.

### What didn't work

- The initial core-only audit did not give a usable embedding target. Inspecting `renderer/controller/BUILD.gn` showed explicit dependencies on modules, platform, core and V8. I changed the graph root before compiling. No compilation diagnostic in the initial sample.

### What I learned

- The local inspector overlay installs a synchronous document through `LocalFrame::ForceSynchronousDocumentInstall` on the initial empty frame. It can exercise Blink without depending on navigation or a URL loader.

### What was tricky to build

- An overlay contains symlinks to a shared distribution. The generator builds real parent directories down to every patched file, writes temporary outputs and replaces only changed paths. It also keeps host code generators separate from the 25.05 Genode cross toolchain.

### What warrants a second pair of eyes

- Review the paths of the source overlays, toolchain header ownership and compiler flags. Check the document lifetime against the frame client callbacks.

### What should be done in the future

- Build the complete static library with the embedding object, inspect link failures, bring up a Genode surface, then run the input and process-lifetime tests.

### Code review instructions

- Review the source diff starting with `configure.py`. Compare controller.ninja and toolchain.ninja in `build/blink/out`. The terminal command is `tmux -L sculpt-lab capture-pane -pt '=blink01:'`.

### Technical details

- Eight logical CPUs and 30 GiB of initial available memory informed the first trial of six workers, leaving two scheduling slots for the service experiment. Debug info is disabled at the end of the compiler command because the source preset still emits -g2. The first trial uses -O1 for consistency with the working host generator. Check elapsed time from Ninja's log.
