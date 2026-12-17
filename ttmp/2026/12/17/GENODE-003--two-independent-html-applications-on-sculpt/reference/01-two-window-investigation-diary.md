---
Title: Two window investigation diary
Ticket: GENODE-003
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-17T07:47:03.500463681-05:00
WhatFor: ""
WhenToUse: ""
---

# Two window investigation diary

## Step 1: Design and deliver the intern guide

I traced the existing application, GUI routing and resource reports before changing code. The design uses two child names and one host binary. The guide is the pre-implementation plan.

### Prompt Context

**User prompt (verbatim)**

> Ok, create a new docmgr ticket, and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, implement, and commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)

**Assistant interpretation** — Implement the two-component experiment proposed after GENODE-002 and keep the design and evidence together.

**Inferred user intent** — Teach a new contributor how to reproduce and assess the lab.

**Commit (code)** — Baseline `5ed3453`.

### What I did

- Created GENODE-003 with docmgr. Related four source files and wrote the guide with three diagrams, pseudocode and a keyboard test.

### Why

- Two views in one Qt process would give a single PD account. Separate children let us observe both accounts.

### What worked

- `remarquee upload bundle` returned `OK: uploaded GENODE-003 Two HTML applications on Sculpt.pdf -> /ai/2026/12/17/GENODE-003`.

### What didn't work

- No delivery failure. The upload confirms cloud acceptance only.

### What I learned

- `child.cc` generates used directly from PD statistics. The manager model retains assigned and available values instead.

### What was tricky to build

- Distinguishing the parent grant from usage required following the report back to `types.h`.

### What warrants a second pair of eyes

- Check that measurements are available even when a child exits and that the two ROM routes select different bytes.

### What should be done in the future

- Build the duo profile and compare both kernels.

### Code review instructions

- Begin with the related files and the GENODE-002 source manifest.

### Technical details

- The 8192 MiB guest adds one 2048 MiB budget to the earlier 6144 MiB guest.
