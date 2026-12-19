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
