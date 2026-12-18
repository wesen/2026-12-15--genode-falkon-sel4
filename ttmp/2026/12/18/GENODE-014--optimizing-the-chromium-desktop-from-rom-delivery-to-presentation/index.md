---
Title: Optimizing the Chromium desktop from ROM delivery to presentation
Ticket: GENODE-014
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-010--integrated-browsing-and-service-recovery/scripts/10-serial/profile.py
      Note: Linux and QEMU recorder
    - Path: repo://ttmp/2026/12/18/GENODE-013--whole-system-profiling-for-sculpt-on-sel4-and-qemu/scripts/core/pack-reserve.sh
      Note: Boot image control
    - Path: repo://ttmp/2026/12/18/GENODE-013--whole-system-profiling-for-sculpt-on-sel4-and-qemu/sources/boot-comparison.csv
      Note: Baseline
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/scripts/build-clock.sh
      Note: Private utilization clock
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/scripts/menu.py
      Note: Time the visible Sculpt menu
    - Path: repo://ttmp/2026/12/18/GENODE-014--optimizing-the-chromium-desktop-from-rom-delivery-to-presentation/sources/kernel.csv
      Note: Experimental controls and failures
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-18T14:00:57.185907793-05:00
WhatFor: ""
WhenToUse: ""
---

# Optimizing the Chromium desktop from ROM delivery to presentation

## Overview

Read the [implementation guide](./design-doc/01-an-intern-guide-to-measuring-and-optimizing-sculpt-from-boot-to-pixels.md) and the [diary](./reference/01-implementation-diary.md). The [build and performance report](https://github.com/go-go-golems/go-go-parc/commit/bfba578) precedes these experiments.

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
