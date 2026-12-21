---
Title: Integrate the low memory Blink desktop
Ticket: GENODE-063
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/06-trial.py
      Note: Launch or test the retained disk
    - Path: repo://ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/16-proof.sh
      Note: Verify the artifact inventory
    - Path: repo://ttmp/2026/12/20/GENODE-063--integrate-the-low-memory-blink-desktop/scripts/20-publication.py
      Note: Validate and render the report
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-20T20:08:22.600825029-05:00
WhatFor: ""
WhenToUse: ""
---

# Integrate the low memory Blink desktop

## Overview

Move the GENODE-061 memory reductions into the Genode fork. The supported target is the trusted x86-64 Fleet desktop with Atlas or Tiles on Genode base-hw. Keep the upstream Chromium stack requests and JIT, and keep ordinary V8 workers on their existing library. Measure the first edit and repeated updates in a guest.

- [Investigation diary](reference/01-investigation-diary.md)
- [Build and evaluation report](design-doc/01-building-the-low-memory-blink-desktop-in-genode.md)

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
