---
Title: SQLite as a Genode service
Ticket: GENODE-022
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Storage ownership transactions and recovery in SQLite
LastUpdated: 2026-12-18T18:54:43.779278734-05:00
WhatFor: ""
WhenToUse: ""
---

# SQLite as a Genode service

One native store owns one private database. Trusted callers issue named, parameterized document operations. An identifier and revision describe a document. A folder and title identify it to a human. The service accepts bounded UTF-8 text and serializes requests. Two clients may compete to update the same revision. Only the first successful update advances it.

Read the [intern guide](design-doc/01-storage-ownership-transactions-and-recovery-in-sqlite.md), [tasks](tasks.md) and [implementation diary](reference/01-implementation-diary.md).

## Service roadmap

- [GENODE-021](../GENODE-021--asynchronous-genode-services-for-standalone-v8/index.md) — Asynchronous Genode services for standalone V8
- [GENODE-022](../GENODE-022--sqlite-as-a-genode-service/index.md) — SQLite as a Genode service
- [GENODE-023](../GENODE-023--serving-http-with-v8-on-sculpt/index.md) — Serving HTTP with V8 on Sculpt
- [GENODE-024](../GENODE-024--multi-client-notes-on-atlas-and-http/index.md) — Multi-client Notes on Atlas and HTTP
- [GENODE-025](../GENODE-025--live-inspection-for-javascript-services/index.md) — Live inspection for JavaScript services

[Measured implementation report](design-doc/02-a-private-sqlite-database-for-genode-components.md) · [Public source](https://github.com/wesen/sculpt-lab/tree/15ec93240d40de1594e182999e4453fbc8d2b754) · Vault commit cf2a032
