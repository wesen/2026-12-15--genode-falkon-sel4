---
Title: Serving HTTP with V8 on Sculpt
Ticket: GENODE-023
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Serving bounded HTTP requests from a JavaScript component"
LastUpdated: 2026-12-18T18:34:50.973003237-05:00
WhatFor: ""
WhenToUse: ""
---

# Serving HTTP with V8 on Sculpt

Use a disposable x86-64 base-hw guest, localhost forwarding and generated data. Serve the packaged document and JSON API with HTTP GET and JSON POST. Support incremental delivery of headers and a fixed-length request body, one request per connection. Bound simultaneous connections, the byte counts and waiting time. This is a loopback research service.

Read the [intern guide](design-doc/01-serving-bounded-http-requests-from-a-javascript-component.md), [tasks](tasks.md) and [implementation diary](reference/01-implementation-diary.md).

## Service roadmap

- [GENODE-021](../GENODE-021--asynchronous-genode-services-for-standalone-v8/index.md) — Asynchronous Genode services for standalone V8
- [GENODE-022](../GENODE-022--sqlite-as-a-genode-service/index.md) — SQLite as a Genode service
- [GENODE-023](../GENODE-023--serving-http-with-v8-on-sculpt/index.md) — Serving HTTP with V8 on Sculpt
- [GENODE-024](../GENODE-024--multi-client-notes-on-atlas-and-http/index.md) — Multi-client Notes on Atlas and HTTP
- [GENODE-025](../GENODE-025--live-inspection-for-javascript-services/index.md) — Live inspection for JavaScript services
