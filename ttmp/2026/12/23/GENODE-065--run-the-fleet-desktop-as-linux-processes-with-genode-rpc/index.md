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
| `scripts/05-memory-test.sh`, `06-memory-mutations.sh` | Test the memory layer, and test the test with four deliberate mistakes |
| `scripts/07-desktop.sh` | Starts the desktop on an invisible screen, takes a screenshot, lists processes |
| `scripts/08-open-notes.sh`, `09-install.sh`, `11-lifecycle.sh` | Open, install, update and remove applications |
| `scripts/10-descriptors.sh`, `12-limit.sh` | Count the open files of core and find the limit |
| `scripts/13-start-time.sh`, `14-stop.py` | Measure the start, test the ways to stop |
| `scripts/15-control.sh`, `16-fill.sh`, `17-attachments.py` | Compare with the original layer under the same workload |
| `scripts/18-owners.py` | Shows which component uses the memory files of core |
| `scripts/probe/` | Configurations, test page, RPC timer and the first patch |

Logs are in `sources/probe`, `sources/memory` and `sources/desktop`, screenshots in `sources/screenshots`. Build trees and extracted programs are in `sources/local`, which Git ignores.
