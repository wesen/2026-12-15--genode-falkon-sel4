---
Title: Implementation diary
Ticket: GENODE-053
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T17:34:58.117506749-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary


## Step 1: Publish the first pass and establish one experimental protocol

I finished the retrospective before creating this ticket. I wrote an integrated guide that treats the six areas as one accounting problem, with a single workload and explicit component boundaries.

### Prompt Context

**User prompt (verbatim)**

> ok create a new design document that describes all these tasks and investigations, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Use a new ticket, but a single design document for all of it. Then, implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill).
>
> Update the tap / viewer when appropriate. I would go even lower on fleet desktop /blink window / v8 worker if possible, or have a proper explawnation of why they need so muchmemory, it's not like they're complex applications at all or have all that much code / data / graphics

**Additional user prompt (verbatim)**

> actually before you stasrt,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).    about this first pass

**Assistant interpretation** — Deliver the first report before starting the investigation, then measure and reduce the costs in the same workload.

**Inferred user intent** — Understand the fixed cost of small independent apps and improve it without merging their isolation domains.

**Commit (code)** — go-go-parc `9a25ea7`. The source copy is under GENODE-052/sources/first-pass-report.md.

### What I did

- Verified the sparse52 SQLite reports, readelf frame counts, releases and prior source traces. Pushed the report, created GENODE-053, added the design guide and eight tasks, related four source files, and used remarquee upload bundle after a dry run.

### Why

- Scope the work using evidence from the previous replay rather than assuming that every byte requested was retained.

### What worked

- The guide contains 3,605 whitespace-delimited words. The upload returned OK for /ai/2026/12/19/GENODE-053. The report has two locally linked figures and a reproducible ELF inspection.

### What didn't work

- The first shell glob for sources/local matched nothing because the directory did not yet exist. A literal GENODE-053--* directory made head fail with No such file or directory. Removed only the empty directories created by this command and resolved the parent ticket first.

### What I learned

- The V8 file-based ICU implementation includes a private new[] plus fread. Blink instead requests a mapped file. This needs separate validation.

### What was tricky to build

- The application pair disappearing and the full desktop changing are different measures. Stopping Tasks removed 108.746 MiB compared with a 109.125 MiB initial charge.

### What warrants a second pair of eyes

- Review the populations, source versus staged inputs and distinction between data-plane RAM and capability accounting.

### What should be done in the future

- Start with the existing binary and staged phases. Use controls before replacing any allocator.

### Code review instructions

- Open design-doc/01, then check its SQL against sparse52.db. The baseline code is in the source checkout at 5b671e3.

### Technical details

- The baseline uses locally built standalone V8 and Blink with packaged Genode libraries, base-hw and two vCPUs. No new browser engine compilation was performed for the report.

## Step 2: Measure worker startup and test the rendering path

I replayed the six applications in separate disk copies with the same two guest CPUs. The entry sample is already 13.30 MiB. Loading ICU adds 16.06 MiB even though the file is only 10,717,680 bytes. Mapping the file read-only brings the measured increase to 8 KiB. This observation is independent of what the V8 heap counter reports.

I then combined the worker change with an application-specific ELF layout and an optional single-buffer renderer. The first two combined runs reached the full and held checkpoints but stalled on relaunch. I kept their observations and screenshots. The direct run passed, including keyboard and pointer input and the second Tasks lifetime.

### Prompt Context

**User prompt** — See Step 1.

**Assistant interpretation** — Reduce the actual per-process charge and make each cause independently inspectable.

**Inferred user intent** — Preserve six windows, eight workers and normal interaction.

**Commit (code)** — 37d44df (genode-sculpt)

### What I did

- Added 01–07, a private core and ROM probe, WORKMEM, ICU and unwind checks, SQLite export and the Fleet footprint Tap board. Ran probe53, owner53, share53, clean53 and direct53.

### Why

- The current worker already contains an isolate-free point. Measuring there keeps the ELF and loaded libraries constant.

### What worked

- probe53 measured 724.97 MiB. Direct paint and mapped ICU with split exception tables measured 510.88 MiB at full and 512.11 on repeat. Tap checked all seven panels.

### What didn't work

- tmux reported `duplicate session: probe53` until I separated the driver and guest names. The private build reported `Library-description file 'core-hw-pc.mk' is missing` until I copied specs.conf. share53 and clean53 stalled on Tasks. No crash cause established.

### What I learned

- The packaged cproc libc uses jemalloc. Its managed anonymous mapping path differs from the libports source I read initially. Correct the reports and test reclamation directly.

### What was tricky to build

- A worker readiness line does not prove the new GUI has painted. Do not impute a repeat checkpoint to a partial run.

### What warrants a second pair of eyes

- Review ICU mapping lifetime, layout relocations, the difference between diagnostics and clean builds, and the direct path's refresh area.

### What should be done in the future

- Verify core lifetimes, allocator policy and repeatability. Keep normal depot binaries intact.

### Code review instructions

- Run 03-unwind.py, 01-build.sh and 02-image.sh from the source root. Replay with GENODE-049 01-replay.py --hold-stop. Run 06-export.py on completed databases.

### Technical details

- The scripts keep disk images, compiler output, raw serial and local state under ignored sources/local. Only aggregate records and selected screenshots go to Git.
