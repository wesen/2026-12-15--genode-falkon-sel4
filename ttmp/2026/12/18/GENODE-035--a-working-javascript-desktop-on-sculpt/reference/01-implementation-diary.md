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
