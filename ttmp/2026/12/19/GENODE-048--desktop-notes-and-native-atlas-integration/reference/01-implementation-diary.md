---
Title: Implementation diary
Ticket: GENODE-048
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Trace the Desktop Notes actor, its original page and the native Atlas integration."
LastUpdated: 2026-12-19T13:35:33-05:00
WhatFor: "Study the lifetime of note data and the tray count."
WhenToUse: "When testing the second Slop desktop app."
---

# Implementation diary

## Step 1: Follow the original Notes actor and page into the Atlas runtime

I inspected the Slop Desktop Notes example and identified a significant difference between the original actor and its HTML client. The actor performs synchronous reads inside an action while the browser awaits capability discovery and receives collection snapshots. The guide separates those two execution contracts and traces the unread count into the native desktop.

### Prompt Context

**User prompts (verbatim)**

> don't do grove, btw. maybe another app?

> ok, desktop notes sounds good


> Ok, create the tickets, or each ticket, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, impement the tickets, in parallel if you want, with each agent commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> After each ticket,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement the planned second application on Sculpt.

**Inferred user intent** — Port Desktop Notes after Relay and verify integration with Atlas.

**Commit (code)** — Documentation stage before implementation.

### What I did

- Read actor.js, desktop.js, index.html and the supplied templates alongside the Fleet and Records APIs. Agreed on desktop_notes as the worker ID and a callback for Atlas badge publication.

### Why

- The second application needs to demonstrate that native HTML packaging is reusable beyond Relay.

### What worked

- The original actor exposes only add, markAllRead and deleteAll. Its page already includes separate quick and single-note layouts.

### What didn't work

- The toy actor count alone cannot update a separate Atlas process. I proposed passing a committed integer through Fleet while reloading the collection through the window connection.

### What I learned

- The original actor trims before slicing to 2000 code units. Its recipient must preserve IDs separate from document contents.

### What was tricky to build

- Using ordinary asynchronous queries directly in the actor would produce a promise instead of the expected count.

### What warrants a second pair of eyes

- Check application isolation and avoid granting private document contents to the shell.

### What should be done in the future

- Publish the guide, import the original actor and exercise a durable round-trip with the page and native guest.

### Code review instructions

- Read the actor recount function and compare the page collection snapshot to the tray badge contract.

### Technical details

- Source lengths were 11174 bytes for index.html, 1264 for actor.js and 3594 for desktop.js.

The reMarkable cloud listed `GENODE-048 Desktop Notes and native Atlas integration` in `/ai/2026/12/19/GENODE-048`. `docmgr task check` initially reported `ticket not found` because the scaffold metadata still named 043. Corrected Ticket in the guide, index and diary before recording completion.
