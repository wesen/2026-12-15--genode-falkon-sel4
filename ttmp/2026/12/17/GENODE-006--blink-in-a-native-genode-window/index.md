---
Title: Blink in a native Genode window
Ticket: GENODE-006
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Blink in a native Genode window"
LastUpdated: 2026-12-17T13:55:27.835032123-05:00
WhatFor: "Build the complete Blink controller closure without Qt and record its linked inputs"
WhenToUse: "Follow this milestone through implementation and validation."
---

# Blink in a native Genode window

This milestone belongs to [GENODE-005](../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md). Read the [design](design-doc/01-from-blink-initialization-to-a-live-document.md) and follow the [implementation diary](reference/01-implementation-diary.md), [tasks](tasks.md) and [changelog](changelog.md).

## Completion criteria

- Build the complete Blink controller closure without Qt and record its linked inputs.
- Bring up a Genode frame, native bindings and software paint.
- Prove live object identity, focused input and repaint on seL4 with a second independent application.
- Document the measurements and publish the milestone report.
