---
Title: Asynchronous Genode services for standalone V8
Ticket: GENODE-021
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Native request and reply sessions for V8 applications
LastUpdated: 2026-12-18T18:51:08.326983173-05:00
WhatFor: ""
WhenToUse: ""
---

# Asynchronous Genode services for standalone V8

Packaged scripts in independent V8 isolates exchange one bounded UTF-8 JSON value in each direction. A client may have one operation in flight on each native session. Separate clients can submit concurrently. A provider may serialize its work on its entrypoint. The test deploys two independent clients. The application and database constitute the next two real users.

Read the [intern guide](design-doc/01-native-request-and-reply-sessions-for-v8-applications.md), [tasks](tasks.md) and [implementation diary](reference/01-implementation-diary.md).

## Service roadmap

- [GENODE-021](../GENODE-021--asynchronous-genode-services-for-standalone-v8/index.md) — Asynchronous Genode services for standalone V8
- [GENODE-022](../GENODE-022--sqlite-as-a-genode-service/index.md) — SQLite as a Genode service
- [GENODE-023](../GENODE-023--serving-http-with-v8-on-sculpt/index.md) — Serving HTTP with V8 on Sculpt
- [GENODE-024](../GENODE-024--multi-client-notes-on-atlas-and-http/index.md) — Multi-client Notes on Atlas and HTTP
- [GENODE-025](../GENODE-025--live-inspection-for-javascript-services/index.md) — Live inspection for JavaScript services

[Measured implementation report](design-doc/02-following-a-javascript-promise-through-a-genode-report-session.md) · [Public source](https://github.com/wesen/sculpt-lab/tree/22bc2d88a8a3fc19292ece2c7c8fe38e7fcb17eb) · Vault commit 3460d44
