---
Title: Implementation diary
Ticket: GENODE-035
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Seven cooperating JavaScript applications on Fleet and Atlas"
LastUpdated: 2026-12-18T20:47:00.888589026-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Plan the desktop

I traced the earlier five-child experiment through the package compiler, broker, records service and view. I chose the existing Fleet profile so we can compare identities, grants and resource accounting with the control run.

### Prompt Context

**User prompt (verbatim)**

> Ok, create a new docmgr ticket for:
>
>
>
> - Notebook — persistent documents, full-text search and autosave.
> - Tasks — independent task management application.
> - Files — filesystem browser.
> - Monitor — live process, memory, capability and IPC inspection.
> - Web server — exposes selected application functionality to the host.
> - Background indexer — headless JavaScript service.
> - Developer console — inspect services and deploy changes without rebooting.
>
> ---
>
> Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Assistant interpretation** — Build and exercise the seven applications in one running guest.

**Inferred user intent** — Make the standalone V8 desktop useful for writing, inspection and live development.

**Commit (code)** — Baseline `fe8cbb5`.

### What I did

- Created GENODE-035 and its tasks. Wrote the analysis and implementation guide with call traces and an acceptance plan.

### Why

- The existing Tasks worker already supplies persistent management. The other six roles fit the same package model. A separate headless search process exposes the cost of keeping a derived index current.

### What worked

- node --input-type=module with node:sqlite created an FTS5 table and matched row ID 1. The records target defines SQLITE_ENABLE_FTS5. GENODE-030 sources/live.txt establishes the renderer charges.

### What didn't work

- The earlier 2 GiB renderer assignment does not fit five windows inside the 5 GiB parent. This is arithmetic, before a new boot. No build attempted yet.

### What I learned

- The manager has a provider profile and the raw HID child report already. Actual directory enumeration belongs in the mounted records component.

### What was tricky to build

- A response acknowledging a durable document does not imply a corresponding search hit. Use the indexed revision as persistent pending work.

### What warrants a second pair of eyes

- Review label-derived authority, in-flight drafts, restart behavior and the outer capability budget.

### What should be done in the future

- Exercise seven workers and five windows on base-hw. Keep raw data under sources/local.

### Code review instructions

- Start at design-doc/01, then inspect fleet/manager.js, worker.js, policy.js and services/include/database.h.

### Technical details

- The 4,288 MiB child plan uses seven 64 MiB workers and five 768 MiB views. Source-built standalone V8 and existing Blink artifacts are the intended inputs.

## Step 2: Add the Fleet interfaces and isolate the native build

The reMarkable cloud accepted the guide before implementation. I reused the two existing worker control sessions and the records component's filesystem. The first native build exposed an include problem, and a second pass revealed a more important initialization-order defect.

I kept the first disk separate from the corrected build. The packer temporarily edits the existing Sculpt manager source and restores it from its EXIT trap. The application commit deliberately excludes that transient edit.

### Prompt Context

See [the original request](#step-1-plan-the-desktop).

**Assistant interpretation** — Build and exercise the seven applications in one running guest.

**Inferred user intent** — Make the standalone V8 desktop useful for writing, inspection and live development.

**Commit (code)** — `ada42e0` — Give Fleet workers scheduled work, directory inspection and staged operator releases. Ticket guide `b431c2e`.

### What I did

- Added the one-shot V8 alarm in services/include/agent.h, the Files-only directory request in database.h, and observe, stage and apply operations. A Console request identifies a previously staged version. The manager repeats the normal release checks. Monitor gets observations without deployment rights.

### Why

- The normal operator reload already implements prepare, catalog update and activation. Reusing it prevents the in-guest and host paths from diverging. A scheduled turn allows Notebook to acknowledge a durable write while the indexer is offline.

### What worked

- remarquee upload bundle returned `OK: uploaded GENODE-035 Seven cooperating applications on Sculpt.pdf -> /ai/2026/12/18/GENODE-035`. scripts/03-host.sh passed the C++ storage fixture, actual Fleet bundle tests and pnpm run check. The original seven package builds ranged from 992 to 7,543 bytes.

### What didn't work

- `bash GENODE-021--*/scripts/01-build.sh studio stage` failed at store.o in libc/sys/types.h:393 with `error: conversion from ‘dev_t’ {aka ‘long long unsigned int’} to ‘int’ may change value [-Werror=conversion]`. Localized a diagnostic pragma around sys/stat.h. The next build warned `‘*this.Services::Agent::env’ is used uninitialized [-Wuninitialized]`. Moved alarm after env and heap in member declaration order.

### What I learned

- An incremental build can accept the old object if a header is edited during compilation. The first main.o timestamp was later than my correction, but the compiler had read the previous source. A warning-free no-op make was insufficient evidence.

### What was tricky to build

- Touched agent.h after compilation ended, then queued a clean dependency rebuild and distinct desktop35 image. The earlier desk35 image must not be used. Use scripts/01-build.sh from the corrected checkout.

### What warrants a second pair of eyes

- Check the derived label in Database::run and the restricted manager operations. A staged release is volatile. The administrator controls the identities that get installed.

### What should be done in the future

- Qualify the timer, mount, capability margin, HTTP client and real native views inside the guest.

### Code review instructions

- Inspect ada42e0 and the two scripts under this ticket. Compare the original control session routes with the added reserved identities.

### Technical details

- The guest uses the existing standalone V8 source archive and the prior Blink build. The first pass used two make jobs. Logs are under sources/local including native35.txt, native35b.txt, check35.txt and repack.txt.
