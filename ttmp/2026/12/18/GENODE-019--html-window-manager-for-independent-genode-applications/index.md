---
Title: HTML window manager for independent Genode applications
Ticket: GENODE-019
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Use HTML, CSS and JavaScript to control desktop layout, window chrome and interaction while retaining independent applications.
LastUpdated: 2026-12-18T17:26:52.527960673-05:00
WhatFor: ""
WhenToUse: ""
---

# HTML window manager for independent Genode applications

Use HTML, CSS and JavaScript to control desktop layout, window chrome and interaction while retaining independent applications.

Read the [project report](design-doc/02-atlas-in-sculpt-window-management-with-blink-and-independent-genode-views.md) for the implementation, the [guest screenshots](sources/screenshots/) and the stock desktop comparison. The [original design](design-doc/01-mounting-live-application-views-inside-a-chromium-desktop.md), [diary](reference/01-design-diary.md) and [tasks](tasks.md) document the work. The [native observer](sources/mount19-qualified.serial), [full desktop](sources/full.serial) and [restart](sources/recovery.serial) traces cover separate tests.

## Desktop roadmap

[GENODE-016](../GENODE-016--reproducible-genode-and-chromium-builds/index.md) · [GENODE-017](../GENODE-017--desktop-startup-and-interactive-performance/index.md) · [GENODE-018](../GENODE-018--javascript-applications-and-native-service-apis/index.md) · [GENODE-019](../GENODE-019--html-window-manager-for-independent-genode-applications/index.md)

016 provides the build. 017 measures performance. 018 supplies the application model. 019 owns window management and can start with existing native windows. Browser compatibility remains a separate follow-up.
