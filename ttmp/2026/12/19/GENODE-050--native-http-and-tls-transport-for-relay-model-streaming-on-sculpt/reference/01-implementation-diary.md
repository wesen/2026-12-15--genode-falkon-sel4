---
Title: Implementation diary
Ticket: GENODE-050
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Move provider streaming and model session execution into the guest.
LastUpdated: 2026-12-19T14:38:30.711727583-05:00
WhatFor: Separate operator provisioning from live model traffic.
WhenToUse: When building an independent Relay client.
---

# Implementation diary

## Step 1: Trace the model path and define the disconnection test

I followed the code from the page to the provider. The Linux dependency includes the Pi event translation and tool loop as well as sockets and TLS.

### Prompt Context

**User prompts (verbatim)**

> what's the linux dependency for llm transport?

> ok add a ticket for the HTTPTLS stuff too. For the new tickets, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.

**Assistant interpretation** — Document a guest-owned provider service and its trust boundaries.

**Inferred user intent** — A new engineer should be able to remove the inference bridge and prove the change in the guest.

**Commit (code)** — Source baseline 7c32875.

### What I did

- Read the vault, Fleet manager, bridge, provider registry, session logic, fetchurl, curl build definitions and generated network VFS.

### Why

- A working bare-metal client must preserve Relay semantics as well as authenticate the provider.

### What worked

- The current curl port links libssl-minimal. The actual vault delegates authorization on the first live request.

### What didn't work

- `cat repos/libports/lib/mk/curl-minimal.mk` returned `No such file or directory`. The 64-bit makefile includes curl-minimal.inc. The example explicitly disables both TLS checks.

### What I learned

- In the real branch the host has access to the provider grant. Local UI storage and inference have different trust boundaries.

### What was tricky to build

- Dynamically supplied credentials and polling must survive tool calls, yet a revoked generation cannot publish to a replacement.

### What warrants a second pair of eyes

- The real provider wire contracts and guest entropy source need separate qualification. No credentials were read.

### What should be done in the future

- Implement the controlled endpoint and trust validation before any live client.

### Code review instructions

- Read the guide and trace Sessions.dispatch, Run.round and disconnectVault. Check curl options against the linked documentation.

### Technical details

- This milestone is a design request. No TLS client or guest-provider test is claimed.

### Delivery

- The reMarkable cloud accepted `GENODE-050 Native HTTP and TLS for Relay.pdf` under `/ai/2026/12/19/GENODE-050`. The design is in research commit 6e47cae and public commit 7825429. The three implementation tasks remain open.
