---
Title: A Qt-free Chromium browser for Genode
Ticket: GENODE-009
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "A Qt-free Chromium browser for Genode"
LastUpdated: 2026-12-17T13:55:33.211020963-05:00
WhatFor: "Produce a complete Qt-free Content graph and source provenance"
WhenToUse: "Follow this milestone through implementation and validation."
---

# A Qt-free Chromium browser for Genode

This milestone belongs to [GENODE-005](../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md). Read the [design](design-doc/01-content-embedding-and-browser-isolation.md) and follow the [implementation diary](reference/01-implementation-diary.md), [tasks](tasks.md) and [changelog](changelog.md).

## Completion criteria

- Produce a complete Qt-free Content graph and source provenance.
- Launch the browser with software display, navigation, keyboard and pointer.
- Verify process isolation, profile handling, network interruption and public HTTPS.
- Publish the browser port results with boundary evidence.
