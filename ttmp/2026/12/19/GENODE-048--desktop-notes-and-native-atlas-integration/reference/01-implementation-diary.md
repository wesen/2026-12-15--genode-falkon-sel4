---
Title: Implementation diary
Ticket: GENODE-048
Status: active
Topics:
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Trace the Desktop Notes actor, its original page and the native Atlas integration."
LastUpdated: 2026-12-19T13:35:33-05:00
WhatFor: "Study the lifetime of note data and the tray count."
WhenToUse: "When testing the second Slop desktop app."
---

# Implementation diary

## Step 1: Follow the original Notes actor and page into the Atlas runtime

I inspected the Slop Desktop Notes example and identified a significant difference between the original actor and its HTML client. The actor performs synchronous reads inside an action while the browser awaits capability discovery and receives collection snapshots. The guide separates those two execution contracts and traces the unread count into the native desktop.

### Prompt Context

**User prompts (verbatim)**

> don't do grove, btw. maybe another app?

> ok, desktop notes sounds good


> Ok, create the tickets, or each ticket, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
>
>
> Then, impement the tickets, in parallel if you want, with each agent commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
>
> After each ticket,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).
>  Commit and push the bsidian vault when done (go-go-parc vault).

**Assistant interpretation** — Implement the planned second application on Sculpt.

**Inferred user intent** — Port Desktop Notes after Relay and verify integration with Atlas.

**Commit (code)** — Documentation stage before implementation.

### What I did

- Read actor.js, desktop.js, index.html and the supplied templates alongside the Fleet and Records APIs. Agreed on desktop_notes as the worker ID and a callback for Atlas badge publication.

### Why

- The second application needs to demonstrate that native HTML packaging is reusable beyond Relay.

### What worked

- The original actor exposes only add, markAllRead and deleteAll. Its page already includes separate quick and single-note layouts.

### What didn't work

- The toy actor count alone cannot update a separate Atlas process. I proposed passing a committed integer through Fleet while reloading the collection through the window connection.

### What I learned

- The original actor trims before slicing to 2000 code units. Its recipient must preserve IDs separate from document contents.

### What was tricky to build

- Using ordinary asynchronous queries directly in the actor would produce a promise instead of the expected count.

### What warrants a second pair of eyes

- Check application isolation and avoid granting private document contents to the shell.

### What should be done in the future

- Publish the guide, import the original actor and exercise a durable round-trip with the page and native guest.

### Code review instructions

- Read the actor recount function and compare the page collection snapshot to the tray badge contract.

### Technical details

- Source lengths were 11174 bytes for index.html, 1264 for actor.js and 3594 for desktop.js.

The reMarkable cloud listed `GENODE-048 Desktop Notes and native Atlas integration` in `/ai/2026/12/19/GENODE-048`. `docmgr task check` initially reported `ticket not found` because the scaffold metadata still named 043. Corrected Ticket in the guide, index and diary before recording completion.

## Step 2: Compile the actor, integrate the page and exercise multiple launches

The first implementation establishes a single Notes writer and two independent readers of its unread state. A host browser ran the built HTML while a second JavaScript context loaded the Fleet package. The database calls went through the same C++ entry point as the guest.

### Prompt Context

See Step 1 for the user request.

**Assistant interpretation** — Run the Slop Desktop Notes page and actor as an independent application on Atlas.

**Inferred user intent** — Exercise the second application with real source, persistent private data, visible unread counts and a desktop shortcut.

**Commit (code)** — `9a37265` in `sculpt-lab/source`

### What I did

- Created the source build and runtime under `studio/desktop-notes`. `build.mjs` reads the example manifest, actor, page and templates. It emits `notes.html` and a staged `desktop-notes` package source, then invokes the Studio compiler to produce `package.json`. Nothing is generated inside the Slop checkout.

### Why

- The unmodified actor expects synchronous reads and performs multiple updates during a single invocation. It runs against a transient Map, then the service commits one SQL statement. `methods.quick(null)` increments an activation counter. The web page handles the changed event, reuses the quick route and returns to the list after a successful save.

### What worked

- `tsc --noEmit` passed. From the Genode source root, `bash "$ticket/scripts/02-test.sh" "$slop"` in tmux passed four successive launches. The host test used the 043 native Records executable source, Chrome, original actor actions, and compiled package. It observed a badge of eight after the first restart, zero after marking all read, and zero documents after confirmed deletion and a new launch.

### What didn't work

- Repeated compilation printed an esbuild warning about imports in package.json. A Fleet manifest uses a different imports field than a Node package. Adding an empty package.json in the generated subdirectory did not silence esbuild reading ancestors. The generated code still passed all checks.

### What I learned

- The C++ Records path and Slop actor preserve the distinction between a JavaScript UTF-16 input limit and byte counts on the wire. Host test payloads reached 24,200 bytes on the page connection and 18,226 bytes in SDK requests. Input with control characters and characters beyond the BMP survived the first restart.

### What was tricky to build

- Blink and the service own separate event queues. The initial read and all later quick events pass through one page queue. A request arriving before the subscription exists will be visible in the first read because the worker holds the activation count.

### What warrants a second pair of eyes

- Inspect `build.mjs` for explicit replacement points. The desktop menu and drop support are local to this document. No native file picker is assumed in the guest. The test uses Playwright file input, a synthetic text drop and an in-page text panel, which are separate forms of evidence.

### What should be done in the future

- Make a saved private Markdown export usable on a guest without host dialogs. Files imports would cause mandatory activation of Files, Notebook and Indexer in Fleet. Keep Notes independent. Verify the real platform shortcut and badge separately.

### Code review instructions

- Read `service.ts` with the original `apps/examples/desktop-notes/actor.js`. Check the `requires` declaration for delete and the page confirmation action. Inspect `scripts/01-notes.mjs` for the boundary between the real actor, test sender and badge receiver.

### Technical details

- The script stores host screenshots in `sources/local/build/notes-{list,quick,export}.png` and logs in `sources/local/048-test.txt`. The active desktop binding is `window.notesChanged()` through `studio/relay/channel.js`. Ctrl+Shift+N is handled by Atlas, while Ctrl+Enter is handled by the page.
