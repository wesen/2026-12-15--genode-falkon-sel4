---
Title: Investigate a 10 MiB budget per Blink window
Ticket: GENODE-061
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Reproduce and account for RAM charged to a visible Tasks view."
LastUpdated: 2026-12-20T14:19:15.990888359-05:00
WhatFor: ""
WhenToUse: ""
---

# Investigate a 10 MiB budget per Blink window

## Overview

Measure the cost of a rendered Tasks window, separate it from worker and system costs, and assess the 10 MiB goal.

- [Analysis and implementation guide](design-doc/01-how-close-can-an-independent-blink-window-get-to-10-mib.md)
- [Investigation diary](reference/01-investigation-diary.md)
- [Experiments](scripts/) and [evidence](sources/)

## Key Links

- **Related Files**: See frontmatter RelatedFiles field
- **External Sources**: See frontmatter ExternalSources field

## Status

Current status: **active**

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
