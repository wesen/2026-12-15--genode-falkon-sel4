---
Title: Linux kernel layer for capabilities and RPC
Ticket: GENODE-069
Status: active
Topics:
    - linux
    - genode
    - sandbox
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources:
    - sources/linux-rpc-guide.md
    - sources/caprpc.tar.gz
Summary: Kernel module gcap for capabilities and calls between Linux processes, as a possible basis for Genode on Linux.
LastUpdated: 2026-12-24T18:48:31.691074653-05:00
WhatFor: ""
WhenToUse: ""
---

# Linux kernel layer for capabilities and RPC

## Overview

A kernel layer for capabilities and calls between processes, so that Genode on Linux no longer needs open files for each capability. `gcap` is a prototype of such a module. It passes its tests in a QEMU guest. Genode does not use it yet.

- [Design and plan](design-doc/01-capabilities-and-calls-between-linux-processes.md)
- [Diary](reference/01-implementation-diary.md)
- [The module](sources/gcap/gcap.c) and [its interface](sources/gcap/gcap.h)
- Imported: [guide](sources/linux-rpc-guide.md), [CapRPC](sources/caprpc/README.md)

## Status

Current status: **active**. Next is step 1 of the plan, two Genode components that use gcap.
