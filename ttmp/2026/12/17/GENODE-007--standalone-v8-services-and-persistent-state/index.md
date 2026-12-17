---
Title: Standalone V8 services and persistent state
Ticket: GENODE-007
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Standalone V8 services and persistent state
LastUpdated: 2026-12-17T14:52:19.941030105-05:00
WhatFor: Build one reusable standalone V8 host with role-specific routes
WhenToUse: Follow this milestone through implementation and validation.
---

# Standalone V8 services and persistent state

This milestone belongs to [GENODE-005](../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md). Read the [design](design-doc/01-process-boundaries-and-state-delivery.md) and follow the [implementation diary](reference/01-implementation-diary.md), [tasks](tasks.md) and [changelog](changelog.md).

## Completion criteria

- Build one reusable standalone V8 host with role-specific routes.
- Connect the collection, notification and resource services using Report and ROM.
- Prove live updates, observer restart and state across a cold boot.
- Document resource measurements and publish the milestone report.
