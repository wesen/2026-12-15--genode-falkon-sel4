---
Title: Investigation diary
Ticket: GENODE-064
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Chronological engineering record for GENODE-064."
LastUpdated: 2026-12-20T22:38:16.060598598-05:00
WhatFor: "Reproduction and development history"
WhenToUse: "When resuming development or checking guest results."
---

# Investigation diary

## Step 1: Identify the browser and define the trials

I checked what the older launcher really loads. Its browser hash is the same as the original one-process build in the prepared depot. GENODE-011 already contains a more useful program with a separate renderer and a measured public page. I picked that program as the source starting point and kept the existing Fleet disk independent of the new build.

I wrote the guide and delivered it before starting implementation. It distinguishes the visible desktop controls, the browser context, the untrusted renderer and the child graph. Its acceptance procedure separates page response, visible content and interaction.

### Prompt Context

**User prompt (verbatim)**

> Ok, create a new docmgr ticket and work it out in detail so Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
> Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill).
>
> We want to be able to visit amazon.com, youtube.com, nytimes.com and have them work properly (or properly document the things that are not easily supported).

**Assistant interpretation** — Integrate the isolated Chromium browsing path with the current Fleet desktop and exercise live sites in the guest.

**Inferred user intent** — Browse public websites with trusted desktop controls and distinguish real process separation, profile behavior and site support.

**Commit (code)** — Control revision `f74d0f7` on `sculpt-source`. Worktree `genode-064-tabs`.

### What I did

- Used docmgr to create the ticket, guide, diary and five tasks. Read `web_browser/gn/browser.cc`, `split_browser/generate.py`, `split_browser/pack.py`, the earlier public trace, the Atlas mount code and Fleet's manager and policy.

### Why

- A retained binary is useful for comparison but cannot be used as proof of process isolation.

### What worked

- `remarquee upload bundle` returned `OK: uploaded GENODE-064 - A browser service for Fleet and Atlas.pdf -> /ai/2026/12/20/GENODE-064`. This confirms cloud delivery. Created the private worktree and launched the two-stage generation with a queued source build.

### What didn't work

- `ls depot/lab/bin/x86_64/desk_browser/local` reported `No such file or directory`. This is a deployment package, not a distinct executable. `sha256sum depot/lab/bin/x86_64/web_browser/local/web_browser` returned `93c35af1…`, also listed by `../desk-hw.img.sha256`.

### What I learned

- The split source imposes a single renderer per pair. Chromium's own sandbox is disabled here. Public tests must not be promoted into a personal account or full site-isolation claim.

### What was tricky to build

- The older proof stitched together pre-existing objects. Current GN graph generation describes the native entry and transport, but a clean binary and disk need a full test.

### What warrants a second pair of eyes

- Review which endpoints can access the NIC, view session, other parent ROMs and Fleet reports. Verify that a session label cannot be selected by a manifest.

### What should be done in the future

- Finish a clean link, check its app and renderer gate separately, then inspect an actual run on the base-hw desktop.

### Code review instructions

- Read the guide and compare the graph to GENODE-011's `sources/split-public.txt`. Check `scripts/01-engine.sh` against GENODE-063's distributed build and GN targets.

### Technical details

- The prior desktop image remains under GENODE-063. The research repository owns this ticket and supporting scripts. Changes to Genode live on the separate branch in wesen/genode-sculpt.
