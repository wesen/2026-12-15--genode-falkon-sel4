---
Title: Implementation diary
Ticket: GENODE-024
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Sharing documents between Blink and a network client"
LastUpdated: 2026-12-18T18:34:56.069369063-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Step 1: Define the experiment and the evidence

The GENODE-018 editor displays a single note, and the service recognizes a single writer. With a second writer, an acknowledgment can arrive after another client has changed the document. Preserve the useful separation between the accepted document and the draft, and move the comparison into a conditional database update. Both clients should be able to save different documents independently and to observe a conflict on the same document.

### Prompt Context

See [GENODE-021, step 1](../../GENODE-021--asynchronous-genode-services-for-standalone-v8/reference/01-implementation-diary.md#step-1-define-the-experiment-and-the-evidence).

**Assistant interpretation** — Sharing documents between Blink and a network client

**Inferred user intent** — Extend the independently replaceable Notes components with tested, observable native services.

**Commit (code)** — Planning checkpoint before implementation.

### What I did

- Reviewed `repos/gems/experiments/workspace/notes/view.tsx`. Reviewed `repos/gems/experiments/workspace/notes/view-test.mjs`.

### Why

- Two independently maintained UIs would complicate conflict tests. A small transport boundary is needed because a normal page has no Genode session.

### What worked

- The previous editor and native callback can be reused.

### What didn't work

- The original Notes store permits only a single writer.

### What I learned

- ROM signals already exist inside Sculpt. A bounded refresh request over HTTP avoids a second wire protocol. Permit only one refresh at a time.

### What was tricky to build

- Last-writer-wins silently loses an existing edit. A collaborative text algorithm would require operation histories and a new document model.

### What warrants a second pair of eyes

- Edit the same revision from both clients. Check that one update wins, the second gets a conflict and the rejected draft remains editable.

### What should be done in the future

- Capture an actual QEMU frame after a remote save and the host page after a local save. Recreate a view and open the retained disk again.

### Code review instructions

- Create two documents in distinct folders and search for a word that occurs in only one body. Verify the same data in the local view and a host browser.

### Technical details

- Two clients, one packaged Atlas view and one ordinary host browser, edit a small collection of plain UTF-8 notes. A note has an integer identifier, revision, folder name, title and body. Creation, selection, full-text search and explicit saves are supported. There is no concurrent character merge. The prototype uses synthetic data on a disposable volume.
