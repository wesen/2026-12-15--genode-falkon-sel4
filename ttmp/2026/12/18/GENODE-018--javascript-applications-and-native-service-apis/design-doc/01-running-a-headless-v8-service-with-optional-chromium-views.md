---
Title: Running a headless V8 service with optional Chromium views
Ticket: GENODE-018
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://genode/repos/gems/experiments/blink/renderer/document.cc
      Note: Main world callbacks
    - Path: repo://genode/repos/gems/experiments/js_services/raw/protocol.js
      Note: Envelope identity and byte limit
    - Path: repo://genode/repos/gems/experiments/js_services/src/app/js_service/main.cc
      Note: Engine lifetime and persistence
    - Path: repo://genode/repos/gems/experiments/workspace/services.ts
      Note: One outstanding edit and state delivery
    - Path: repo://genode/repos/gems/sculpt/option/js_services
      Note: Existing routes
    - Path: repo://ttmp/2026/12/18/GENODE-018--javascript-applications-and-native-service-apis/scripts/01-envelope.mjs
      Note: Protocol boundary cases
ExternalSources: []
Summary: Define a JavaScript app package and a capability-based connection between its service and its views.
LastUpdated: 2026-12-18T16:12:12.219328824-05:00
WhatFor: ""
WhenToUse: ""
---

# Running a headless V8 service with optional Chromium views

Imagine closing a Notes window while its service still owns a saved document. Reopening a window should show the committed text, even if the old renderer no longer exists. This example gives us a precise way to decide which state belongs to a graphical view and which state belongs to the application.

The service owns the accepted document and its revision. The view owns its current selection, scroll position and unsaved draft. Both run JavaScript compiled from the same application source tree. Each process has its own V8 isolate, which means an independent heap and execution context. A reference to a DOM node has meaning only inside the view. A change crosses the process boundary as data.

## The first supported application

Build one local, trusted Notes package on the x86-64 base-hw desktop. It runs with zero or one attached writable view. A test client can take the writer role instead of the GUI in the headless deployment. It stores one bounded UTF-8 note with an integer revision. The user can open a view, edit, save, close and reopen it. The service can restart and restore the last committed snapshot from its private mounted volume.

The guest's disposable disk policy still applies. Persistence across service restart in one guest is distinct from persistence after closing QEMU. The latter test requires an explicitly retained disposable test overlay. Do not infer it from the default launcher.

This example establishes three reusable properties. An app can operate with no display. Its UI can use normal HTML, CSS and JavaScript. Its capabilities are the routes granted to its components. A JavaScript field naming a service cannot create an operating-system permission.

```text
                 one package, two executable contexts

shared model.ts ──┬─ service bundle → js_service with standalone V8
                  │                      │ owns state and /data
                  │                      │
                  │             request  ▲   ▼ state + ack
                  │                      │   │
                  │                 report_rom
                  │                      │   │
                  └─ view bundle → local Blink document → Gui → wm
                                           │
                                     DOM and draft
```

In Genode, a Report publisher submits bytes to a service. A ROM client reads a data object and can receive an update signal. A report-to-ROM service exposes the latest report under an authorized label. Two consecutive writes may become one visible update. This explains why the design permits a single unresolved edit per writer. A stream of unacknowledged edit events would lose information even if every individual Report call succeeded.

## Existing code to follow

Start in the pinned Genode tree at `repos/gems/experiments/`. These are working extension points.

1. **Service entry.** `js_services/src/app/js_service/main.cc` reads `/role` and `/service.js`. The engine builds an isolate, compiles the service expression and retains a callable receiver. Follow `Engine::invoke`, `receive`, the store branch and `replace`. The host chooses the available output channels, checks lengths and performs file operations.
2. **Application protocol.** `js_services/raw/protocol.js` supplies `valid` and `fits`. `raw/store.js` illustrates restoration, duplicate requests, revision changes, acknowledgments and space reserved for a future response. This is the behavioral model for Notes.
3. **Component routes.** `repos/gems/sculpt/option/js_services` connects the current panel, service roles and report bus. Trace `panel -> request` to `js_store` and the corresponding state publication. Notes needs its own scoped routes. Sharing the Folio store channel would give unrelated applications access to the same data.
4. **View binding.** `blink/renderer/document.cc` installs `genode.request`, `genode.publish` and the callback object in the main world in `DidCreateScriptContext`. `blink_state` enters the active main-world context and invokes `genode.onstate`. The C contract in `document.h` says callback strings are borrowed. Copy before deferring a request and deliver replies through the owning entry point.
5. **UI code.** `workspace/services.ts` already implements a pending command, generation and sequence matching, state snapshots and Redux Toolkit Query. `workspace/build.mjs` and `workspace/build` show the existing bundle and pnpm build. Use those patterns in the app package. Do not give the public Web browser the local application's bindings.

The host that connects those layers also needs a change. In `blink/src/app/blink_window/main.cc`, `Window` currently distinguishes the panel from the counter profiles, selects fixed areas and wires Folio's request and evaluation channels. Add an explicit Notes host profile with a request publisher and a state subscriber. Suppress the console evaluation capability. Handle initial publication and view closure in that profile. Reuse the renderer and input translation rather than copying the entire panel component.

## ijc8 — make a service before a window

Add a new application directory under the experiments tree with a shared TypeScript model, a service entry, a React view entry, local HTML and CSS, and a package recipe. Build both bundles using the existing workspace toolchain. Compile the service to a self-contained expression that returns the receiver expected by the C++ engine. The standalone host does not currently load Node modules, browser APIs or an application-level import resolver.

The first package uses a fixed `notes` role in the existing host. Factor the store's bounded read and replace logic into a helper used by the existing store and Notes. The service gets a private data mount and labels for its request and output. The view gets only its packaged assets, Gui, request publication and state input. The service needs neither Gui nor Nic. Avoid giving JS arbitrary filesystem paths. A package name selects installed configuration, never an unrestricted host file.

The simplest alternative is to keep all state in a React component and serialize on close. That loses the headless service and makes renderer failure a data-loss event. A generic filesystem API would require authority and path semantics that this one-document example does not need. Keep persistence in the native host and domain logic in the shared source module.

Proposed on-wire records for a note at revision 7:

```json
{"generation":"view1","seq":1,"action":"save","baseRevision":7,"body":"Read about GUI sessions"}
```

```json
{"revision":8,"body":"Read about GUI sessions","ack":{"generation":"view1","seq":1}}
```

The pair `generation, seq` identifies a request. The revision identifies the document version it edited. They serve different purposes. A newly attached writer receives a fresh generation from the parent, encoded in the existing protocol format. It starts its request counter at one. The service must see the current attachment before accepting edits. Bind the writer to the routed session and have the native supervisor revoke the previous writer before rebinding. A guessed generation is never sufficient authorization.

Add a small attachment record to the trusted deployment configuration. The parent assigns the current writer identity and provides it to the view and service through separate read-only config routes. On writer replacement the supervisor withdraws the previous route, advances the identity, then enables the replacement. Have the service reject a retained request from the previous generation before applying the reducer. Without this check a newly started receiver could consume an old report before the new view ever sends a command. The current Folio protocol alone does not supply this lifecycle management.

### Save, acknowledge and restore

Proposed logic for the first service, with the existing native persistence boundary shown explicitly:

```text
on restore:
    validate the stored body, revision and last acknowledgement
    publish the current snapshot before the view can edit

on save from the routed active writer:
    validate the encoded record and request identity
    if the request matches the last accepted identity:
        publish the persisted snapshot again
    else if its baseRevision differs from the current revision:
        return the current state with a conflict acknowledgment
    else:
        compute next state using the shared reducer
        reserve enough bytes for the largest supported acknowledgment
        pass the candidate to the native host
        replace the stored record including the acknowledgment
        publish the committed snapshot
```

The engine currently calls back into the host with a candidate record. Keep the decision to publish after successful replacement. If the write fails after JS constructed a candidate, discard the speculative state by reloading the committed record before processing further saves. A missing file in a new empty volume initializes a blank note. A corrupt existing record needs an explicit diagnostic, not silent initialization. Exercise interruption before and after replacement. File replacement alone does not prove power-loss durability.

The last acknowledgment is enough only for the supported single writer and single outstanding request. On reconnect, compare the authoritative snapshot with the pending identity before retrying. A stale writer must never overwrite the new state. Keep the draft visible on conflict and offer a deliberate reload or a new save against the current revision.

## m1ic — attach the local document

Keep the same model functions in both bundles. The view may compute a preview or validate input immediately. The service rechecks every command and has final authority. Sharing one isolate would couple the lifetimes of the service and renderer, and a DOM object could no longer be assumed to belong to a separately restartable process. Sharing source and exchanging immutable records achieves the intended application model with the existing boundaries.

The proposed app-facing functions below are local TypeScript functions. The native boundary underneath them already exists.

```text
subscribe(listener)   receive the validated state snapshot and later replacements
save(draft, revision) submit one encoded command and await its matching ack
detach()              remove listeners and invalidate pending view callbacks

on Save:
    keep the draft in the view
    call save with the observed revision
    show pending until matching state arrives
    clear pending only for this generation and sequence
```

Use a Redux Toolkit slice for draft, dirty state and selection. Extend the RTK Query pattern from Folio for state and mutation. Keep the DOM editable while one save is pending, but never publish a second unresolved edit. When the response arrives, preserve edits made after submission. Deliver the initial state after the handler has been installed, including when the service started first. On close, destroy only the view. GENODE-019 can later present this ordinary Gui client without knowing anything about the Notes protocol.

## 2i91 — measure the boundary and test recovery

The service's existing Report buffer is 4,096 bytes including a trailing NUL. The [host probe](../scripts/01-envelope.mjs) evaluates the checked-in `protocol.fits` against six messages. Its [results](../sources/probe.csv) include a string with only 2,076 UTF-16 code units that requires 4,097 bytes including the terminator. A check based on JavaScript string length alone would accept that oversized record.

Run `node scripts/01-envelope.mjs` from this ticket with the submodule present. The sample envelope isolates encoding cost. It omits the revision used by the final save protocol. Compute the limit on the actual serialized command **and** the resulting state with acknowledgment space. Reuse `protocol.fits` and the native byte checks. Never infer a universal character limit from the sample.

| Test | Evidence required |
|---|---|
| Headless boot and save | No browser or Gui route in the service. A test writer observes a revision and persisted body. |
| Attach after headless save | The rendered note matches the initial state without a synthetic edit. |
| Duplicate and stale callbacks | Replay of the accepted command leaves the revision unchanged. A delayed acknowledgment cannot complete another writer's command. |
| Service exits around replacement | Restart restores one consistent state. Reconciliation avoids applying the edit twice. |
| Renderer exits with an open note | The service survives. Opening a fresh view restores committed data and exposes the distinction from unsaved edits. |
| Bad message or route | Reject an oversized snapshot, a malformed request and a command from an ungranted component. A public page has no Notes binding. |

Capture the service identity, request identifiers, revision, guest quotas and rendered result. Use generated test text. Do not record private note bodies. Compare a service-only boot with attachment and view recreation using the GENODE-017 event model.

**Later**

- Multiple simultaneous writers need a deliberate concurrency and history policy.
- Large documents need a dataspace or file protocol with independent quotas.
- A dynamic application installer and a general-purpose JS system API can follow once another app demonstrates a concrete requirement.
