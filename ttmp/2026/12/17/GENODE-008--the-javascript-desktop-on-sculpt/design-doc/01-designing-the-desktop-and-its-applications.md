---
Title: Designing the desktop and its applications
Ticket: GENODE-008
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/17/GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md
      Note: Shared intern guide and roadmap
ExternalSources: []
Summary: Designing the desktop and its applications
LastUpdated: 2026-12-17T13:55:31.87881417-05:00
WhatFor: Implement the collection, live console, notifications and process display
WhenToUse: Before implementing or reviewing this milestone.
---

# Designing the desktop and its applications

Part 3 of the [GENODE-005](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/index.md) roadmap. The [intern guide](../../GENODE-005--a-javascript-desktop-on-sel4-with-blink-and-independent-v8-services/design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md) introduces the shared system, build and test environment.

## Start with the content

The display is the existing 1024 by 768 guest viewport. The core task is to compare a public page with saved items and edit a note without losing the page. A second task is to inspect and change local state through a JavaScript console. A third is to inspect the resources of a running component. The user explicitly requested a clean, elegant, functional design. Empty decorative controls, sample account details and synthetic metrics are excluded. A screen should have one obvious current task, a clear way to move to another view and enough space to read actual content.

Use a restrained visual system built around a warm neutral background, dark typography, one distinct accent, carefully drawn small icons and a monospace face for command text and numeric readouts. Prefer lines, alignment and changes of type weight to repeated enclosing cards. Give the collection a readable list and a selected-item detail area. Use natural text for state changes. Maintain an unobtrusive place for the most recent notification. The service display shows live labels and units. Its graph, if present, contains only actual samples.

```text
workspace navigation                          system state
----------------------------------------------------------
main reading or editing area  |  selected collection entry
                              |  title, origin, note
                              |  save or remove
----------------------------------------------------------
contextual result of the last action
```

This diagram describes relative priority. Determine coordinates from the measured GUI area and the font in the guest. A running console can occupy an independent window or a separately focused view. When the browser is not available, expand the real local applications to make use of the display. A browser mockup would make the screenshots misleading.

## Compose existing services

Study `repos/gems/sculpt/option/duo_wm`, the previous `native_duo` deployment and `repos/gems/experiments/html_window/counters.inc`. Keep the native GUI sessions and routing. A single process for every screen simplifies placement but cannot demonstrate browser replacement with a surviving local UI. Keep the external browser separate and use normal DOM components for related views of one trusted app. Reuse the Genode layouter to establish the initial geometry and keyboard focus. A tab change should retain the document's state and move focus to a useful element.

Write local application source in TypeScript with React and Redux Toolkit using pnpm. Package the script, CSS and any icons into the trusted document, with local font data mounted by the host. Use the existing runtime's state and action operations. Local signals are inputs to the store. Do not manufacture a local HTTP service solely to represent a ROM notification. Use RTK Query where the application actually has a request and result boundary. For the console route submitted code to its own narrowly authorized V8 instance. Never evaluate a page title, report value or saved note as executable code.

```text
user selects a saved item
    keep its stable identity in local view state
user saves an edit
    submit the operation with the current writer identity
    show a pending indicator and retain the draft
collection publishes the matching revision
    render the authoritative record and announce completion
browser disappears
    free its visible area and keep the editor and console live
```

The display must consistently represent external state. The absence of a process, an unavailable data source, a pending edit and an empty collection have different meanings. When a service is delayed, show the last measured value with its status. Handle long titles and multibyte notes using actual text layout. Keep keyboard focus visible against every surface. Verify pointer, Tab, Enter, editing, dismissal, return to the previous view and repeated focus changes.

## Review and proof

The fast iteration path uses a host browser to check the actual compiled trusted document with controlled sample inputs. Label such renders as previews. Capture the seL4 desktop through the QEMU monitor before and after every primary action. Inspect the whole frame at native resolution, compare alignment, clipping and type weight, and remove noise before adding features. Record which handlers, service messages and revisions correspond to the displayed transitions. Test with both an empty store and a real previously saved entry. Review a browser replacement while keeping visible unsaved console input and confirm the local process identity and text survive.

## Later

- Additional resolutions and touch input need independent layout and interaction testing.
- General desktop theming and arbitrary third-party application installation do not help demonstrate the measured workflows.
