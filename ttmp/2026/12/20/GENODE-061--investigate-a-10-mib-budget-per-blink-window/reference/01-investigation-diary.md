---
Title: Investigation diary
Ticket: GENODE-061
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-20T14:20:10.788015561-05:00
WhatFor: ""
WhenToUse: ""
---

# Investigation diary

## Step 1: Establish a baseline for one visible UI process

I checked the merged Atlas desktop before estimating another allocator saving. The Fleet policy already selects worker_libc.lib.so for the graphical child. GENODE-060 also changed other memory flags, so I separated that comparison from the new workload.

### Prompt Context

**User prompt (verbatim)**

> ok, Let's create a new docmgr ticket and study this in depth, so we can figure out ideally how to reduce this to like 10 MB or whatever. Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Save every script and such in the ticket. commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Assistant interpretation** — Investigate the cost of one live Blink view and give a new engineer a reproducible path toward the requested size.

**Inferred user intent** — Distinguish costs that scale with the app from costs imposed by each process. Keep measurements and decisions recoverable.

**Commit (code)** — The first ticket commit records scope and the image survey.

### What I did

- Created GENODE-061, a guide and diary with docmgr. Read policy.js, blink_window/main.cc, Studio and the GENODE-060 memory experiment.
- Probed KVM, the Fleet lock, debugfs at the partition offset, esbuild 0.25.12 and a one-pixel PIL image. The index file was 356589 bytes.

### Why

- Interpret 10 MB as a rounded target of 10 MiB charged by the nested init to tasks_ui. Record the worker independently.

### What worked

- The lock was available, KVM accessible and the image readable. The filesystem had 143 GiB free.

### What didn't work

- The previous description of slab as a possible next step was stale. The merged source already routes the library.

### What I learned

- The memory build records PA and code at specific points. Heap and capacity probes are separate compile-time options.

### What was tricky to build

- Read the section sizes from the deployed executable because the build and the retained desktop could have diverged.

### What warrants a second pair of eyes

- Check which policy and library shipped with the image. Keep loaded code separate from writable segment extents.

### What should be done in the future

- Run the unchanged Tasks service with progressively less UI work in fresh disposable guests.

### Code review instructions

- Start at scripts/00-image.sh and the four reports in GENODE-060/sources/memory. Confirm the boot image remains read-only.

### Technical details

- Genode e9d3b36147b8a225de9b015bdb1a540d7165bd02, lab 8556187. The probe used sgdisk -i 3 and debugfs -R stat. No host environment dump.
