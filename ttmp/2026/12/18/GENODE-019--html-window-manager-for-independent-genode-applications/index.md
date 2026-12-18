---
Title: HTML window manager for independent Genode applications
Ticket: GENODE-019
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Use HTML, CSS and JavaScript to control desktop layout, window chrome and interaction while retaining independent applications."
LastUpdated: 2026-12-18T16:11:51.84612595-05:00
WhatFor: ""
WhenToUse: ""
---

# HTML window manager for independent Genode applications

Use HTML, CSS and JavaScript to control desktop layout, window chrome and interaction while retaining independent applications.

Read the [design and implementation guide](design-doc/01-mounting-live-application-views-inside-a-chromium-desktop.md) before taking the first [implementation task](tasks.md). The [design diary](reference/01-design-diary.md) records the investigation. [Probe results](sources/host-rectangles.csv) are checked in. The [native guest trace](sources/mount19.serial) shows a single live mount. Guest-rendered HTML decorations remain open.

## Desktop roadmap

[GENODE-016](../GENODE-016--reproducible-genode-and-chromium-builds/index.md) · [GENODE-017](../GENODE-017--desktop-startup-and-interactive-performance/index.md) · [GENODE-018](../GENODE-018--javascript-applications-and-native-service-apis/index.md) · [GENODE-019](../GENODE-019--html-window-manager-for-independent-genode-applications/index.md)

016 provides the build. 017 measures performance. 018 supplies the application model. 019 owns window management and can start with existing native windows. Browser compatibility remains a separate follow-up.
