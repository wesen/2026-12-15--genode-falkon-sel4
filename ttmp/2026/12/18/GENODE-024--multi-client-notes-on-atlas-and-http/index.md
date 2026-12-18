---
Title: Multi-client Notes on Atlas and HTTP
Ticket: GENODE-024
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Sharing documents between Blink and a network client"
LastUpdated: 2026-12-18T18:34:54.33030167-05:00
WhatFor: ""
WhenToUse: ""
---

# Multi-client Notes on Atlas and HTTP

Two clients, one packaged Atlas view and one ordinary host browser, edit a small collection of plain UTF-8 notes. A note has an integer identifier, revision, folder name, title and body. Creation, selection, full-text search and explicit saves are supported. There is no concurrent character merge. The prototype uses synthetic data on a disposable volume.

Read the [intern guide](design-doc/01-sharing-documents-between-blink-and-a-network-client.md), [tasks](tasks.md) and [implementation diary](reference/01-implementation-diary.md).

## Service roadmap

- [GENODE-021](../GENODE-021--asynchronous-genode-services-for-standalone-v8/index.md) — Asynchronous Genode services for standalone V8
- [GENODE-022](../GENODE-022--sqlite-as-a-genode-service/index.md) — SQLite as a Genode service
- [GENODE-023](../GENODE-023--serving-http-with-v8-on-sculpt/index.md) — Serving HTTP with V8 on Sculpt
- [GENODE-024](../GENODE-024--multi-client-notes-on-atlas-and-http/index.md) — Multi-client Notes on Atlas and HTTP
- [GENODE-025](../GENODE-025--live-inspection-for-javascript-services/index.md) — Live inspection for JavaScript services
