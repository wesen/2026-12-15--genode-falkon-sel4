---
Title: Implementation diary
Ticket: GENODE-047
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "A programmable desktop with reviewed deployments"
LastUpdated: 2026-12-19T13:37:16.193807503-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Trace the requested behavior and define the boundary

I traced a proposed dashboard from a Relay tool card to the Fleet candidate queue and the Atlas review connection. The model can request a program while installation authority stays in the shell.

### Prompt Context

**User prompts (verbatim)**

> What would be some pretyt "chunky" tickets. Also, I want the first major app to be ported to be relay, carrying over the lunaroute + qwen4 on bling.local LLM settings.
>
> Study and answer concisely

> Ok, create the tickets, or each ticket, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, impement the tickets, in parallel if you want, with each agent commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> After each ticket,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement and qualify A programmable desktop with reviewed deployments in the Relay series.

**Inferred user intent** — Run the actual workbench, preserve the model choices and establish a reproducible guest experiment.

**Commit (code)** — Planning and baseline probe before implementation.

### What I did

- Compared the actual provider manifests, Monitor and the Atlas launcher with the request.

### Why

- A successful end-to-end test must make a real program persist and perform useful work.

### What worked

- The earlier guest already had a candidate queue, a monitored application sample and a persistent catalog.

### What didn't work

- An unrestricted method forwarding API would collapse all user decisions into the page. I excluded it at design time.

### What I learned

- The current budget fits only six 704 MiB windows with nine 64 MiB workers.

### What was tricky to build

- A model proposal must retain its identity across review and approval.

### What warrants a second pair of eyes

- Verify that neither a generated label nor a tool result is executable in Fleet.

### What should be done in the future

- Test rejection, live monitoring and reopening the approved program.

### Code review instructions

- Read the scoped imports and compare them to the provider export schemas.

### Technical details

- Record counters as broker calls and report memory use separately from quota.

## Step 2: Separate a Relay proposal from a trusted installation

I registered two tools in the original Relay registry, ran the guest with four independent providers and used the Atlas review view twice. The desired evidence was a program that could be launched on a cold desktop with Relay stopped.

### Prompt Context

See Step 1 for the original user messages.

**Assistant interpretation** — Implement and qualify A programmable desktop with reviewed deployments in the Relay series.

**Inferred user intent** — Run the actual workbench, preserve the model choices and establish a reproducible guest experiment.

**Commit (code)** — 7c32875, public 96c2384 and vault aea7800

### What I did

- Added optional imports to Fleet, a named observation table, a precompiled dashboard template and candidate validation. The TypeScript service imports the existing Monitor report parser. I installed Tasks, Notebook, Indexer, Files, Monitor, Relay and the vault on r4.

### Why

- Starting every observation provider at Relay startup consumes windows before any query. Keeping these grants optional lets the operator start the providers they need. The new dashboard still requires Monitor at every launch.

### What worked

- The trace shows one task, zero documents, zero file names and a 2,537-character Monitor report. The first proposal was declined. The second was installed, started at epoch 12 and showed 14 children. The screen changed when I selected calls.

### What didn't work

- Requests to install directly and to select an unknown metric were refused. These were deliberate negative cases. The first six-window setup also included Observatory. I stopped that disposable preview before starting the dashboard to stay within the graph budget.

### What I learned

- An accepted package lives in the persistent catalog. It needs no private database to recover a metric selection. Each sample is reconstructed from Monitor.

### What was tricky to build

- The initial observation used seven packages. After installation, eight were registered. After a cold restart only Monitor at epoch 1 and desk_metrics at epoch 2 ran when I started the saved dashboard. Those states are independent.

### What warrants a second pair of eyes

- The broker counter includes monitoring calls themselves. The two screenshots of the same four children after restart differed by one completed call although both showed 350.7 MiB and 464 caps.

### What should be done in the future

- Consider multiple identities only when a second reviewed dashboard needs to coexist with the first. Preserve the separate decision path in Atlas.

### Code review instructions

- Review scripts/desktop.js, sources/protocol.txt and [the proposal](../sources/screenshots/r4-review.png), [the installed dashboard](../sources/screenshots/r4-dash.png) and [the independent restart](../sources/screenshots/r4-reboot.png).

### Technical details

- pnpm run check passed. Template package size was 4,102 bytes before adding selection and origin. A provider sample after clicking Calls reported 25 successful Monitor jobs with no failures. Guest tests used a deterministic provider for these requests.
