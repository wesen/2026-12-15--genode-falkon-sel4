---
Title: Live inspection for JavaScript services
Ticket: GENODE-025
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Tracing a save from HTTP to SQLite and back
LastUpdated: 2026-12-18T19:15:53.022821522-05:00
WhatFor: ""
WhenToUse: ""
---

# Live inspection for JavaScript services

One developer, the three service components and the local and remote editors of 024. Present recent operation names, outcomes, request correlation, counts and measured durations where available. Show RAM and capability usage from Sculpt as separate sampled values. All observations must remain bounded and must omit note contents, search terms and raw HTTP messages.

Read the [intern guide](design-doc/01-tracing-a-save-from-http-to-sqlite-and-back.md), [tasks](tasks.md) and [implementation diary](reference/01-implementation-diary.md).

## Service roadmap

- [GENODE-021](../GENODE-021--asynchronous-genode-services-for-standalone-v8/index.md) — Asynchronous Genode services for standalone V8
- [GENODE-022](../GENODE-022--sqlite-as-a-genode-service/index.md) — SQLite as a Genode service
- [GENODE-023](../GENODE-023--serving-http-with-v8-on-sculpt/index.md) — Serving HTTP with V8 on Sculpt
- [GENODE-024](../GENODE-024--multi-client-notes-on-atlas-and-http/index.md) — Multi-client Notes on Atlas and HTTP
- [GENODE-025](../GENODE-025--live-inspection-for-javascript-services/index.md) — Live inspection for JavaScript services

[Measured implementation report](design-doc/02-measuring-a-notebook-save-across-v8-and-sqlite.md) · [Public source](https://github.com/wesen/sculpt-lab/tree/0d17a8eb40776c253f83ef1b46f41d690a227ff3) · Vault commit 8853a6f
