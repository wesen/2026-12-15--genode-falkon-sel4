---
Title: Hand the processor from caller to server in a patched Linux kernel
Ticket: GENODE-070
Status: active
Topics:
    - linux
    - genode
    - sandbox
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Guest kernel with one more exported function, so that caller and server share a processor. 6.0 to 2.4 us in a virtual machine, unproven on hardware.
LastUpdated: 2026-12-24T20:40:48.348989773-05:00
WhatFor: ""
WhenToUse: ""
---

# Hand the processor from caller to server in a patched Linux kernel

## Overview

Linux often wakes a called server on another processor than its caller. This ticket patches the guest kernel so that both stay on one processor, and uses that in the module `gcap` of GENODE-069.

- **Done:** guide, patch, implementation, tests, measurements. A free call takes 2.4 instead of 6.0 µs in the virtual machine.
- **Dropped:** a second patch that also prefers the called server as the next task. It made calls 10 % slower.
- **Limits:** most of the gain is caused by the virtual machine. Six callers of one server that does nothing complete 8 to 14 % fewer calls.
- **Open:** this kernel has not been booted on a real computer.

Start with [the guide](./design-doc/01-handing-the-processor-from-caller-to-server.md). The [diary](./reference/01-implementation-diary.md) contains what failed.

## Key Links

- **Related Files**: See frontmatter RelatedFiles field
- **External Sources**: See frontmatter ExternalSources field

## Status

Current status: **active**

## Topics

- linux
- genode
- sandbox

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
