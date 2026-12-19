---
Title: Implementation diary
Ticket: GENODE-036
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Atlas desktop and session restoration"
LastUpdated: 2026-12-18T21:33:04.204452708-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Establish the boundary and deliver the guide

I followed the Atlas registry from the Gui client label into Redux and identified where to attach catalog and session state. I used the existing manager and reserved a separate Report connection for the trusted shell.

I stored the guide in the ticket before implementation and delivered it to the reMarkable cloud.

### Prompt Context

**User prompts (verbatim)**

> ok, create the tickets 036-041 and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable. (for each ticket).
>
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

> after each ticket, wr write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement and qualify Atlas desktop and session restoration as one of six coordinated milestones.

**Inferred user intent** — Advance the standalone V8 desktop with measured guest behavior and a reusable intern guide.

**Commit (code)** — Baseline cf19161 in the Genode checkout.

### What I did

- Created the ticket, guide, diary and tasks with docmgr. Reviewed the GENODE-035 data and code paths before writing.

### Why

- The existing launcher knows only live window handles. The package catalog is the authority for stopped applications.

### What worked

- The local Node probe returned the JSON application order from an SQLite upsert, and a compiled service factory returned Hello. The cloud returned OK: uploaded for GENODE-036 under /ai/2026/12/18/GENODE-036.

### What didn't work

- The first tmux heredoc for the ticket batch created an empty log and no workspace. I created 036 with docmgr directly and placed the other commands in its scripts/00-tickets.sh. The batch then created all six workspaces.

### What I learned

- A persistent position has to be keyed by package ID. A native view handle is only meaningful within a live desktop.

### What was tricky to build

- Keeping the admin path independent from worker replies is necessary during startup and live change.

### What warrants a second pair of eyes

- Review trusted labels and the matching behavior under asynchronous startup. The old five-view allocation must also be checked with a sixth view.

### What should be done in the future

- Run an integrated base-hw guest after the six guide uploads and check real process reports.

### Code review instructions

- Read design-doc/01 and its file references, then compare the event paths with the preceding ticket’s replay.

### Technical details

- The baseline used two virtual CPUs and 12 GiB with existing source-built V8 and Blink components. No new guest result claimed yet.
