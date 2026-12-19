---
Title: Independent JavaScript applications on Sculpt
Ticket: GENODE-030
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-18T20:43:12.031293575-05:00
WhatFor: ""
WhenToUse: ""
---

# Independent JavaScript applications on Sculpt

## Overview

One experimental desktop with dynamically managed JavaScript services, manifest grants, independent windows, typed RPC and developer tools.

- [Intern guide](design-doc/01-building-a-javascript-application-manager-with-genode-init-and-atlas.md)
- [Implementation diary](reference/01-implementation-diary.md)
- [Measured implementation report](design-doc/02-running-independent-javascript-applications-on-sculpt-with-genode-init-v8-and-blink.md)
- [Replay transcript and build hashes](sources/evidence.txt)

The final configuration uses 3,072 capabilities per Blink window and 12,288 for the Fleet parent. These measurements supersede the initial 10,000 per window in the pre-implementation guide. See section 11 of the report for the allocation failure and revised budget.

## Status

Current status: **complete**

## Topics

- genode

## Tasks

See [tasks.md](./tasks.md) for the current task list.

## Changelog

See [changelog.md](./changelog.md) for recent changes and decisions.

## Structure

- design/ - Architecture and design documents
- reference/ - Prompt packs, API contracts, context summaries
- playbooks/ - Command sequences and test procedures
- scripts/ - Temporary code and tooling
- various/ - Working notes and research
- archive/ - Deprecated or reference-only artifacts
