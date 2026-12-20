---
Title: Optional page profiling and sparse memory on base-hw
Ticket: GENODE-057
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T20:17:14.633233491-05:00
WhatFor: ""
WhenToUse: ""
---

# Optional page profiling and sparse memory on base-hw

## Overview

Measured the optional PC profiler in Fleet and verified shared zeros, private writes, grouped faults and explicit release. The page-activity board has two phases and 96 heat cells. The article and screenshots are in go-go-parc at 56eead6.

## Reading order

- [Measuring page activity and serving sparse memory in genode](./design-doc/01-measuring-page-activity-and-serving-sparse-memory-in-genode.md)
- [Reading page activity and allocating sparse memory on base hw](./design-doc/02-reading-page-activity-and-allocating-sparse-memory-on-base-hw.md)
- [Implementation diary](./reference/01-implementation-diary.md)

## Status

Current status: **complete**

## Topics

- genode

## Tasks

See [tasks.md](./tasks.md) for the current task list.

## Changelog

See [changelog.md](./changelog.md) for recent changes and decisions.

## Reproduction

See [scripts](./scripts/) for builds and verification, and [sources](./sources/) for the measurements and figures.
