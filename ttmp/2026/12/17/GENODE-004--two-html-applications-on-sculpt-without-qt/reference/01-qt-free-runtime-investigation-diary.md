---
Title: Qt free runtime investigation diary
Ticket: GENODE-004
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-17T10:17:14.965033601-05:00
WhatFor: ""
WhenToUse: ""
---

# Qt free runtime investigation diary


## Step 1: Identify the page contract and deliver the intern guide

I created the ticket and compared the existing browser graph with the two actual pages. The aim is an interactive HTML form running its original JavaScript. I chose litehtml with the retained V8 target objects for this experiment. This changes layout engines and leaves a full Blink port for separate work. I delivered the guide before implementing the guest.

### Prompt Context

**User prompt (verbatim)**

> /goal build the same demo but without qt. Create docmgr ticket + Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>  then implement and commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Assistant interpretation** — Build and verify a Qt-free version of the two HTML clients on Sculpt, with a guide before implementation.

**Inferred user intent** — Keep HTML and real JavaScript responsible for the two independent applications and make the runtime dependencies auditable.

**Commit (code)** — Baseline `fbd6d925b86900954e22a923b847aeef0bde3afd`. The guide and input survey are in this documentation commit.

### What I did

- Read the baseline code, V8 generated inputs, litehtml v0.10 at `9bc84b8b8d15a4e50f18b327aa30955048b441c2` and Genode GUI clients. Ran `ninja -C <output> -t inputs headless_shell` in tmux, extracted unique Chromium paths and compared against the source inventory. Wrote a guide with diagrams, references and an explicit acceptance trace.

### Why

- Headless would keep Blink but the measured graph still requires unavailable inputs. Reusing V8 keeps the original page computation and the previous engine build history.

### What worked

- The target has 163 direct V8 objects, embedded startup data and `icudtl.dat`. The retained Genode depot has Vera fonts and the TrueType reader. Docmgr doctor passed. `OK: uploaded GENODE-004 Building a Qt free HTML runtime on Genode and seL4.pdf -> /ai/2026/12/17/GENODE-004`.

### What didn't work

- `ls -l /dev/kvm` inside the sandbox gave `No such file or directory`. The host check found the device. `git ls-remote --tags https://github.com/litehtml/litehtml.git` returned `ssh: Could not resolve hostname github.com: Name or service not known` inside the sandbox. The authorized network retry succeeded.

### What I learned

- The 39 Headless subtree files were insufficient. Of 29,193 named paths in the wider inventory 263 were absent. The selected source archive can support a separate V8 link if its auxiliary libraries are supplied.

### What was tricky to build

- V8's platform libraries are thin archives and reference the original build directory. The guest must use the target objects, not tools compiled for the build host.

### What warrants a second pair of eyes

- Check that the native port keeps the inline script unchanged and that the final image check inspects plugin names and dynamic libraries.

### What should be done in the future

- Build the native app, test the live page and prove that Qt is absent from the disk.

### Code review instructions

- Start at `design-doc/01-building-a-qt-free-html-runtime-on-genode-and-sel4.md` and `sources/headless-survey.txt`.

### Technical details

- The guide is 3,863 whitespace-delimited words with frontmatter. The upload receipt verifies delivery to the cloud. Physical tablet synchronization was not tested.
