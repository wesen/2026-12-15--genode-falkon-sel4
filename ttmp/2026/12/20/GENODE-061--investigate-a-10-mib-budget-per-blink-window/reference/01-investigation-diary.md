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

## Step 2: Validate the comparison with a real Tasks update

I ran two pilots to verify the read path, visibility and operator request. One small document displayed First light on a 952 by 1023 tile, although the serial trace included a refused call. I fixed the startup overlap before collecting the series. The full client painted the stored row in the same layout.

### Prompt Context

**User prompts** — See Step 1.

**Assistant interpretation** — Test a way to reduce private UI memory without changing how tasks are persisted.

**Inferred user intent** — Identify whether a 10 MiB goal should drive a new view, a new client or a deeper change.

**Commit (code)** — `ec01557` contains the initial survey and runner. The following commit adds the corrected probe and collection checks.

### What I did

- Used the retained mem62.img, the GENODE-010 boot driver and parser, GENODE-006 HMP driver and Studio deploy.py. Built the diagnostic document with the existing esbuild binary. A replaces nothing, B replaces only the view function, C and D replace the client document.

### Why

- An empty web page without a real worker would miss the cost of the state bridge. An entirely different binary would change both the loader and the renderer.

### What worked

- C8 and A0 returned value 1 for call tasks add. The former showed First light. The retained image SHA-256 begins 81184f93. PIL identified the complete interior changing color in C1.

### What didn't work

- `python3 -B 02-run.py C0 A0` stopped with `the volume is not clean`. Repeating as C9 with e2fsck diagnostics exposed `Unconnected directory inode 216 (was in /depot/lab/raw/fleet)`. Skipping mkdir for existing directories on the private copy passed all five checks.
- `python3 -B 02-run.py C8 A0` showed `Error: notebook request refused` in C8. Both an eager read and Watch requested the first state. Removed the eager call. All pilots are excluded.

### What I learned

- Channel::Watch immediately arms with a dash and later re-arms before notification. Channel::Client::send rejects an overlapping request. Controlled single writes avoid ambiguous generations.

### What was tricky to build

- The old script chooses the destination by its own path. I relocated it in a temporary directory, removed its directory creation loop and kept readback, cmp and e2fsck. No other ticket changed.

### What warrants a second pair of eyes

- Verify that the unchanged package in C/D still supplies view and style strings. No conclusion about a specific JS library follows from replacing the whole client.

### What should be done in the future

- Finish the reverse-order repeat. Test retained geometry separately using the zoom command in commands.ts.

### Code review instructions

- Inspect the read handler in scripts/01-document.ts, the temporary image transform and finally block in scripts/02-run.py, then region and serial filters in scripts/03-evidence.py.

### Technical details

- The pilot and main sequence run separately in tmux. Each boot takes the Fleet lock, uses two vCPUs and 12288 MiB memfd RAM on KVM, then releases a temporary qcow2. A 12 s pause matches GENODE-060. Only diagnostic code uses a bare DOM to remove Studio from the comparison.
