---
Title: JavaScript applications and native service APIs
Ticket: GENODE-018
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Define a JavaScript app package and a capability-based connection between its service and its views.
LastUpdated: 2026-12-18T18:25:05.562004779-05:00
WhatFor: ""
WhenToUse: ""
---

# JavaScript applications and native service APIs

Define a JavaScript app package and a capability-based connection between its service and its views.

Read the [design and implementation guide](design-doc/01-running-a-headless-v8-service-with-optional-chromium-views.md) for the original scope and the [task list](tasks.md) for completion status. The [design diary](reference/01-design-diary.md) records the investigation. [Probe results](sources/probe.csv) are checked in. The [implementation report](design-doc/02-saving-a-note-across-v8-and-blink-process-restarts.md) explains the measurements and limits. [Guest checks](sources/verification.txt) cover two service interruptions and two editor replacements.

Run `./try-notes` from `/home/manuel/code/others/sculpt-lab` and use F12 to show Atlas. The installed demo starts with generated data. Its QEMU disk is disposable. The report is also in the go-go-parc vault under Research/2026/12/18 at commit 84021fc.

## Desktop roadmap

[GENODE-016](../GENODE-016--reproducible-genode-and-chromium-builds/index.md) · [GENODE-017](../GENODE-017--desktop-startup-and-interactive-performance/index.md) · [GENODE-018](../GENODE-018--javascript-applications-and-native-service-apis/index.md) · [GENODE-019](../GENODE-019--html-window-manager-for-independent-genode-applications/index.md)

016 provides the build. 017 measures performance. 018 supplies the application model. 019 owns window management and can start with existing native windows. Browser compatibility remains a separate follow-up.
