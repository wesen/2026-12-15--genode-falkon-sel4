---
Title: One V8 process per Fleet worker on Linux
Ticket: GENODE-067
Status: active
Topics:
    - linux
    - v8
    - sandbox
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Run the manager, each worker and the database service as sandboxed processes with limits, using our own V8."
LastUpdated: 2026-12-23T23:28:20.317481895-05:00
WhatFor: ""
WhenToUse: ""
---

# One V8 process per Fleet worker on Linux

The windows of Fleet applications already run in sandboxes on Linux (GENODE-066). This ticket moves the JavaScript behind them out of the shared Node process.

- [Guide](./design-doc/01-how-fleet-workers-run-as-separate-v8-processes-on-linux.md)
- [Diary](./reference/01-implementation-diary.md)
- [Tasks](./tasks.md)
- Code: local branch `genode-066-native`, worktree `/home/manuel/code/others/sculpt-lab/g66`
