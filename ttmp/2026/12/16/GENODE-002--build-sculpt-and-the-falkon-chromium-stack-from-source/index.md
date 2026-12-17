---
Title: Build Sculpt and the Falkon Chromium stack from source
Ticket: GENODE-002
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Source builds and guest tests for Falkon and a standalone HTML window on two kernels.
LastUpdated: 2026-12-17T01:35:56.459496106-05:00
WhatFor: ""
WhenToUse: ""
---

# Build Sculpt and the Falkon Chromium stack from source

## Overview

Rebuild the x86_64 Sculpt system and Falkon with QtWebEngine from source for seL4 and base-hw. See the [investigation diary](reference/01-source-build-investigation-diary.md) and [required binaries](sources/closure).

## Key Links

- [Technical report](design-doc/01-building-chromium-from-source-for-genode-and-sel4.md)
- [Image checksums](sources/images.sha256)
- [Guest screenshots](sources/screenshots/)
- [Source and data inputs](sources/source-archives)

## Status

The source build and guest tests are complete. The standalone seL4 application required a second boot.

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
