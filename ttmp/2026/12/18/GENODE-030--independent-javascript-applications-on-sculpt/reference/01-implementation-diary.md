---
Title: Implementation diary
Ticket: GENODE-030
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Design and implementation evidence for the independent application manager"
LastUpdated: 2026-12-18T20:15:23.713420063-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Establish the system boundary

I started from the single active service in GENODE-029 and compared the existing child routes with init’s implementation. This ticket covers all five stages, leaving the proposed 035 demonstration for later.

### Prompt Context

**User prompt (verbatim)**

> ok, group 030-034 actually into onebig ticket, and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Implement, ccommit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> THen write a super long  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Consolidate 030 through 034 and investigate the whole path from installation to resource observation.

**Inferred user intent** — Support concurrent JavaScript applications with distinct process lifetimes in Sculpt.

**Commit (code)** — Basis 6239282

### What I did

- Read the existing supervisor, Report transport, deployment and Genode init sources. Created the ticket, design document, six tasks and this diary using docmgr.

### Why

- Maps of closures cannot isolate faults or allocate independent quotas. A second init can host each service and its optional renderer.

### What worked

- The existing nano3d deployment routes a config ROM to a dynamic producer. The source for sandbox children supports a version change on a single start node.

### What didn't work

- ls /dev/kvm returned No such file or directory in the restricted view. The approved build context exposes the device. Only 1.8 GiB remained in /dev/shm. Use separate disk-backed staging for this image.

### What I learned

- The outer depot deployer can rewrite the last label element. Keep the routed identity in the nested label.

### What was tricky to build

- A worker needs a waiting receive path distinct from its outgoing calls. The manager must not hold the catalog queue while a response needs that queue.

### What warrants a second pair of eyes

- Check that grants affect Genode routes and that records keys come from authenticated sessions.

### What should be done in the future

- Boot a separate fleet guest and compare observed identities, including the surviving neighbor.

### Code review instructions

- Read design-doc/01, then repos/os/src/init/main.cc and repos/gems/src/app/depot_deploy/child.h.

### Technical details

- The prior guests on ports 8080 and 8081 remain independent. Use base-hw, source V8 and Blink, and a dedicated operator socket.

## Guide delivery

The reMarkable cloud accepted the intern guide in /ai/2026/12/18/GENODE-030.

## Step 2: Connect the manager to init and qualify the host path

I built the manager, worker and the first three packages. Host replay succeeded, but the first running desktop reported a corrupt fleet package. The distinction between a desired start and a real child caught the defect before any application could be declared ready.

### Prompt Context

See [the original request](#step-1-establish-the-system-boundary).

**Assistant interpretation** — Consolidate 030 through 034 and investigate the whole path from installation to resource observation.

**Inferred user intent** — Support concurrent JavaScript applications with distinct process lifetimes in Sculpt.

**Commit (code)** — 2bf3a78, 650b784, 72b3980, bddd799, 360236a and 753f6fa

### What I did

- Reused Dynamic_rom_session and Static_root in graph.h. Extended the existing Agent for manager and worker roles, added a separate receive session, staged a fleet package and tested its actual bundled scripts with scripts/04-host.mjs. The CLI, per-session storage and Atlas paths were developed in separate scoped commits. The guide cloud result was OK: uploaded GENODE-030 - Independent JavaScript applications on Sculpt.pdf.

### Why

- Genode already owns resource accounting and child reconciliation. JavaScript generates policy and handles catalog changes. Distinct sessions let a waiting worker accept an incoming job while its outgoing service can still progress.

### What worked

- The CLI private socket fixture exercised all eleven verbs. The storage host test in scripts/80-storage.cc preserved different values despite conflicting names. The Atlas label, placement and Playwright tests passed. The Node probe of DatabaseSync bound ?1 and returned 7. Host replay reached 6 after a live +5 replacement and confirmed a surviving Tasks service. The guest successfully reported manager -> call and Fleet ready packages=0.

### What didn't work

- git diff --cached --check flagged trailing spaces on the prompt. I trimmed those. services/build studio first failed with “Database::directory should be initialized in the member initialization list” then “memset is not a member of Genode”. Added value initialization and used ::memset. The first pack said “sculpt/fleet-pc.sculpt not present in any repository”. Added the profile. The next pack captured early JS before staging finished. Readback caught “differ: byte 551, line 17”. I refreshed both programs and the HTML, then ran tool/check-sculpt-image on the derived disk. All 28 ELFs passed. The host mock initially returned raw SQLite strings, causing “Cannot read properties of null (reading 'id')”. I matched the actual response encoding. Tcl could not open /dev/stdin from a Node socket so the test writes its generated configuration before tool/hid check.

### What I learned

- An image can pass file readback and still fail depot package resolution. An empty report and perpetual starting state prompted a Sculpt screenshot. It said “corrupt lab/pkg/fleet/local”. Resolving every ROM against the image archives identified the missing DejaVu and Lato files. Added all remaining staged Notebook raw assets to fleet and retained the license texts.

### What was tricky to build

- Genode writes HID state on a one-way Report session. Normal service commands return a response. The state session must return to idle without waiting for a response reader. The operator belongs only to the manager.

### What warrants a second pair of eyes

- Review the database label lookup, the capability grant path in policy.js and the handling of a worker that exits with an outstanding job. The host test cannot establish the identity supplied by real nested init.

### What should be done in the future

- Exercise the repaired image and check actual resource reports, renderer labels, stop, restart and cold recovery.

### Code review instructions

- Start at fleet/stage.py and the deployment file. Run python3 -B repos/gems/experiments/workspace/studio/fleet/stage.py and node GENODE-030/scripts/04-host.mjs using the actual ticket path. Host emulation is separate from guest qualification.

### Technical details

- QEMU uses 12 GiB of guest memory and two vCPUs. The separate 5 GiB init allocation covers two 2 GiB renderers and the smaller service children. A single address in the lab HTTP domain explains the one-network-child admission rule. V8 and Blink are the existing source builds, the nested init comes from genodelabs 2026-10-26.
