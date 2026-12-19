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

## Step 2: One Notebook editor in Blink and Chrome

Both transports rendered the same 327,557-byte document. An Atlas draft survived a stale write. Chrome read the subsequent Atlas edit at revision 3 before and after a cold boot.

### Prompt Context

See the [original request](../../GENODE-021--asynchronous-genode-services-for-standalone-v8/reference/01-implementation-diary.md#step-1-define-the-experiment-and-the-evidence).

**Assistant interpretation** — Sharing documents between Blink and a network client

**Inferred user intent** — Edit and search multiple documents in two clients and reconcile changes

**Commit (code)** — Public Sculpt Lab 9ba9cb5cbdcdf14a3c9cc855c79bf96cdbcfb6be

### What I did

- Built e2a182c with pnpm run check and node build.mjs Notebook. Ran 01-stage.sh edit24a. Used guest24a and restore24 with the same a.qcow2. Executed 02-host.mjs seed, edit and synced around 03-atlas.py open, choose, draft, save, reload, draft, save and reopen.

### Why

- The original single writer state ROM would have needed a reply selector. Reuse the per-session response signal, keep local drafts private and put the comparison in SQLite.

### What worked

- Host creation in two folders, full-text search, remote conflict, manual resolution, PS/2 editing, restart and cold recovery all produced the expected events. Read sources/replay.txt beside the screenshots.

### What didn't work

- The first repeat of draft reached the guest but the monitor refused to overwrite the first PNG. Preserved the first conflict, added the -again capture suffix and continued from the edited view without typing twice.

### What I learned

- The sidebar can contain revision 2 while the current draft still correctly references revision 1. Never advance an edited draft based on summary traffic.

### What was tricky to build

- The native renderer paints immediately after a service event. Commit React state synchronously on results, serialize native commands and recheck dirty state after a refresh.

### What warrants a second pair of eyes

- The exact bundle hash and overlay recovery logs accompany five captures. Distinguish persisted notes from unsaved drafts. No collaborative merge was attempted.

### What should be done in the future

- Measure the traffic due to periodic queries and separate driver timings from application measurements.

### Code review instructions

- Follow the workspace notebook entry point from transport to refresh to write. Compare conflict.png, remote.png and synced.png with the sequence in 02-host.mjs.

### Technical details

- In parallel the clean Chromium compiler reached search engine choice code. Added the explicit optional header in 0c30e81 and mirrored it into the reproducibility ticket.

## Step 3: Publish the milestone

Committed the full article in go-go-parc as 5465f9c and pushed main. The public implementation is 9ba9cb5cbdcdf14a3c9cc855c79bf96cdbcfb6be. The implementation report and evidence remain in this ticket.
