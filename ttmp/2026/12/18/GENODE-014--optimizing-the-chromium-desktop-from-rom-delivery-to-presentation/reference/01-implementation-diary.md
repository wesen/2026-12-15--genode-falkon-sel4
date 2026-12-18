---
Title: Implementation diary
Ticket: GENODE-014
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-18T14:00:57.766250801-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Establish a measured baseline and deliver the intern guide

The first deliverable was the go-go-parc chapter. I followed the linked inputs from deployed hashes to compiler commands and examined CPU counters on the same builds. Only after publication did I create this ticket and send the guide.

### Prompt Context

**User prompt (verbatim)**

> ok, create a new ticket, and flesh all of this out in a design doc: Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> ---
>
> But first,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Publish the existing work first, then turn the performance hypotheses into reproducible experiments.

**Inferred user intent** — Let someone new to this desktop identify and optimize a bottleneck without losing the control.

**Commit (code)** — go-go-parc bfba578ac0f1713e854e0528185a855c6370cb69, pushed to main.

### What I did

- Read the deployment routes, session code and original SQLite data. Created GENODE-014 with docmgr, related three inputs and the parser, wrote the guide and requested bundle delivery.

### Why

- A target name alone cannot identify the engine linked into the guest. Different V8 builds have different runtime properties.

### What worked

- remarquee upload bundle returned OK: uploaded GENODE-014 - Optimizing Sculpt from boot to pixels.pdf -> /ai/2026/12/18/GENODE-014. This is cloud delivery. The article was pushed first.

### What didn't work

- The initial restricted ls /dev/kvm reported No such file or directory. The authorized host check showed the kvm character device. sgdisk -p ../desk-budget.img initially returned command not found. Including /usr/sbin resolved it.

### What I learned

- The two baseline runs showed roughly 97 percent of exits on one device between storage and the browser marker. Exit frequency does not establish cost.

### What was tricky to build

- CMake selects the FSGSBASE instruction path before the Genode makefile rewrites the generated header to MSR mode. Read the final header before designing any kernel variant.

### What warrants a second pair of eyes

- The observation window includes several services. It cannot isolate a driver or JavaScript function.

### What should be done in the future

- Compare CPU counts with a reversed pair schedule. Keep timed runs sequential.

### Code review instructions

- Read design-doc/01, then inspect GENODE-013 sources/boot-comparison.csv and GENODE-010 scripts/10-serial/profile.py.

### Technical details

- Lab checkout at 70c179b plus existing experiments. Source-built Chromium objects from the Qt WebEngine build, native browser host, standalone source-built V8 service. No new binary was required to establish this control.

