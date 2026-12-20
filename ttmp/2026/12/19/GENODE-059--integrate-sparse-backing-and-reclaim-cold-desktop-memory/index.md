---
Title: Integrate sparse backing and reclaim cold desktop memory
Ticket: GENODE-059
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: ""
LastUpdated: 2026-12-19T20:35:57.585936463-05:00
WhatFor: ""
WhenToUse: ""
---

# Integrate sparse backing and reclaim cold desktop memory

## Overview

Replayed six desktop configurations, tested the lifetime of PA and V8 backing and verified the interactive pressure trigger. Smaller PA units saved 8.75 MiB at Full with 242 additional capabilities. The broad coverage policy remains the default. The article and screenshots are in go-go-parc at 10391f7.

The follow-up report compares two libc builds across eight boots. The six views saved 54.05 MiB on average on Intel and 54.90 MiB on AMD. Timing remains inconclusive. See go-go-parc eef5ae6 and the [two-host measurements](./sources/two-hosts.json). The disposable build artifacts were cleared after verification.

## Reading order

- [Integrating and reclaiming memory across libc blink and v8](./design-doc/01-integrating-and-reclaiming-memory-across-libc-blink-and-v8.md)
- [Reclaiming memory in a blink desktop with allocator ownership](./design-doc/02-reclaiming-memory-in-a-blink-desktop-with-allocator-ownership.md)
- [What a 46 MiB Blink window can give back](./design-doc/03-what-a-46-mib-blink-window-can-give-back.md)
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
