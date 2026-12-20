---
Title: Investigate a 10 MiB budget per Blink window
Ticket: GENODE-061
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Reproduce and account for RAM charged to a visible Tasks view.
LastUpdated: 2026-12-20T14:41:45.03642453-05:00
WhatFor: ""
WhenToUse: ""
---

# Investigate a 10 MiB budget per Blink window

## Overview

Ten boots measured an average 39.85 MiB for the stock Tasks view and 21.29 MiB for a color-only control. A separate worker consumed 5.75 MiB. The guide explains what prevents a 10 MiB independent view in this configuration, the distinct effect of zoom on client quota, and the next experiments. No production code changed.

The reMarkable upload was acknowledged for `/ai/2026/12/20/GENODE-061/GENODE-061 - A 10 MiB Blink window.pdf`.

- [Analysis and implementation guide](design-doc/01-how-close-can-an-independent-blink-window-get-to-10-mib.md)
- [Investigation diary](reference/01-investigation-diary.md)
- [Experiments](scripts/) and [evidence](sources/)

## Key Links

- **Related Files**: See frontmatter RelatedFiles field
- **External Sources**: See frontmatter ExternalSources field

## Status

Current status: **complete**

## Topics

- genode

## Tasks

See [tasks.md](./tasks.md) for the current task list.

## Changelog

See [changelog.md](./changelog.md) for recent changes and decisions.

## Structure

- design-doc/ - Architecture and design documents
- reference/ - Prompt packs, API contracts, context summaries
- playbooks/ - Command sequences and test procedures
- scripts/ - Reproducible image survey, guest harness and offline accounting
- sources/ - Trial records, arithmetic and selected screenshots
- various/ - Working notes and research
- archive/ - Deprecated or reference-only artifacts
