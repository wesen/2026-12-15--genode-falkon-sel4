---
Title: Reproducible Genode and Chromium builds
Ticket: GENODE-016
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Recover the desktop from a fresh checkout and make incremental builds inspectable."
LastUpdated: 2026-12-18T16:11:51.649351432-05:00
WhatFor: ""
WhenToUse: ""
---

# Reproducible Genode and Chromium builds

Recover the desktop from a fresh checkout and make incremental builds inspectable.

Read the [design and implementation guide](design-doc/01-rebuilding-the-desktop-from-pinned-sources.md) before taking the first [implementation task](tasks.md). The [design diary](reference/01-design-diary.md) records the investigation. [Probe results](sources/probe.csv) are checked in. The [distcc runbook](reference/02-building-chromium-with-distcc-on-uu-local.md) covers the isolated engine build and restart procedure.

## Desktop roadmap

[GENODE-016](../GENODE-016--reproducible-genode-and-chromium-builds/index.md) · [GENODE-017](../GENODE-017--desktop-startup-and-interactive-performance/index.md) · [GENODE-018](../GENODE-018--javascript-applications-and-native-service-apis/index.md) · [GENODE-019](../GENODE-019--html-window-manager-for-independent-genode-applications/index.md)

016 provides the build. 017 measures performance. 018 supplies the application model. 019 owns window management and can start with existing native windows. Browser compatibility remains a separate follow-up.
