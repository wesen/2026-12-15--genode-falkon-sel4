---
Title: Implementation diary
Ticket: GENODE-022
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Storage ownership transactions and recovery in SQLite"
LastUpdated: 2026-12-18T18:34:49.03373117-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Define the experiment and the evidence

SQLite is a library linked into a process. A database service is a process that owns the SQLite connection and exports operations to other processes. The distinction matters in this tree. In Genode libc, F_GETLK reports an unlocked file and F_SETLK and F_SETLKW return success. A second process must never open the same writable database on the assumption that those calls provide mutual exclusion.

### Prompt Context

See [GENODE-021, step 1](../../GENODE-021--asynchronous-genode-services-for-standalone-v8/reference/01-implementation-diary.md#step-1-define-the-experiment-and-the-evidence).

**Assistant interpretation** — Storage ownership transactions and recovery in SQLite

**Inferred user intent** — Extend the independently replaceable Notes components with tested, observable native services.

**Commit (code)** — Planning checkpoint before implementation.

### What I did

- Reviewed `repos/ports/run/sqlite-speedtest.run`. Reviewed `repos/libports/src/lib/libc/file_operations.cc`.

### Why

- Linking SQLite into each client makes the file visible to all clients and relies on unsupported locking semantics.

### What worked

- A Python sqlite3 3.45.1 control updated one row then zero rows for two conditional updates at revision one.

### What didn't work

- Genode libc reports successful lock calls without providing exclusive ownership.

### What I learned

- A custom file format is smaller for one note. The next application needs multi-record transactions and text search.

### What was tricky to build

- Test the normal SQLite VFS first. If it cannot provide the required operations, keep a bounded in-memory database and replace a serialized binary snapshot through Genode's file service. Measure write amplification before accepting the latter.

### What warrants a second pair of eyes

- Restart on the same volume. Check the text, revision, search results and integrity check. Distinguish a cold guest restart on a retained overlay from an abrupt device power loss.

### What should be done in the future

- Try quotes and non-ASCII input. Ensure SQL syntax cannot be supplied through a title. Reject requests exceeding the encoded reply budget.

### Code review instructions

- Probe the guest build with a real create, conditional update, conflict and search. The host SQLite 3.45.1 control used two 4,096-byte pages for one tiny table and changed one row then zero with the same base revision.

### Technical details

- One native store owns one private database. Trusted callers issue named, parameterized document operations. An identifier and revision describe a document. A folder and title identify it to a human. The service accepts bounded UTF-8 text and serializes requests. Two clients may compete to update the same revision. Only the first successful update advances it.
