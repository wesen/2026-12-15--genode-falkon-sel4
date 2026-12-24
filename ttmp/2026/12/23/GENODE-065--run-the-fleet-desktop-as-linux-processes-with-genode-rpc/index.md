---
Title: Run the Fleet desktop as Linux processes with Genode RPC
Ticket: GENODE-065
Status: active
Topics:
    - genode
    - linux
    - blink
    - v8
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Run the unchanged V8 workers and Blink windows of the Fleet desktop as Linux processes on Genode's base-linux layer."
LastUpdated: 2026-12-23T20:03:42.329519709-05:00
WhatFor: ""
WhenToUse: ""
---

# Run the Fleet desktop as Linux processes with Genode RPC

## Overview

The Fleet desktop runs on Genode in QEMU. This ticket makes the same program files run directly on the Linux host, as one process per component, with Genode's own RPC between them. The work consists of memory fixes in `repos/base-linux` and a start script for the whole desktop.

## Documents

- [Guide: how the Fleet desktop runs as Linux processes](./design-doc/01-how-the-fleet-desktop-runs-as-linux-processes.md)
- [Implementation diary](./reference/01-implementation-diary.md)
- [Tasks](./tasks.md) and [changelog](./changelog.md)

## Where the code is

The code is on the branch `genode-065-linux`, in the worktree `/home/manuel/code/others/sculpt-lab/g65`. It starts from `sculpt-source` at `f74d0f7`.

## Scripts

| Script | Purpose |
|---|---|
| `scripts/01-build.sh` | Builds core, the loader, init and the Linux drivers |
| `scripts/02-files.sh` | Copies files out of a Sculpt disk image without mounting it |
| `scripts/03-probe.sh` | Runs the two first experiments: V8 workers and one Blink window |
| `scripts/04-processes.sh` | Prints memory, mappings and open files of each running component |
| `scripts/probe/` | Configurations, test page, RPC timer and the first patch |

Logs are in `sources/probe`, screenshots in `sources/screenshots`. Build trees and extracted programs are in `sources/local`, which Git ignores.
