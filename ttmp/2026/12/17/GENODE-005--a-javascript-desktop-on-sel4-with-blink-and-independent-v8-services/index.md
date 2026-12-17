---
Title: A JavaScript desktop on seL4 with Blink and independent V8 services
Ticket: GENODE-005
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Build a Qt-free Chromium desktop on seL4 alongside standalone V8 services."
LastUpdated: 2026-12-17T13:46:49.674009696-05:00
WhatFor: "Track the roadmap and its milestone tickets."
WhenToUse: "Start here for the project."
---

# A JavaScript desktop on seL4 with Blink and independent V8 services

Start with the [intern guide](design-doc/01-building-a-qt-free-chromium-desktop-for-genode.md). It describes the existing system, the implementation sequence and how to distinguish rendering, service, persistence and browsing results. The [diary](reference/01-implementation-diary.md) records the experiments and decisions. See the [task list](tasks.md) and [changelog](changelog.md) for current progress.

## Roadmap

1. [GENODE-006](../GENODE-006--blink-in-a-native-genode-window/index.md) brings up a Qt-free Blink frame and a shared document context.
2. [GENODE-007](../GENODE-007--standalone-v8-services-and-persistent-state/index.md) builds separate V8 components with routed state and persistent storage.
3. [GENODE-008](../GENODE-008--the-javascript-desktop-on-sculpt/index.md) turns the services into a clean, functional desktop.
4. [GENODE-009](../GENODE-009--a-qt-free-chromium-browser-for-genode/index.md) implements the independent networked Chromium browser.
5. [GENODE-010](../GENODE-010--integrated-browsing-and-service-recovery/index.md) checks the integrated experience and reports public site and controlled sign-in results independently.
6. [GENODE-011](../GENODE-011--a-chromium-renderer-in-a-separate-genode-process/index.md) brings the measured separate Chromium renderer into a visible Sculpt session.

The previous standalone V8 demonstration is GENODE-004. Its Gumbo and litehtml renderer is useful for comparisons. The new target requires actual Chromium rendering.
