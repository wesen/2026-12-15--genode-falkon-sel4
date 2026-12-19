---
Title: Atlas desktop and session restoration
Ticket: GENODE-036
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Atlas desktop and session restoration
LastUpdated: 2026-12-18T22:01:42.869090557-05:00
WhatFor: ""
WhenToUse: ""
---

# Atlas desktop and session restoration

## Overview

Atlas desktop and session restoration. This milestone belongs to the coordinated GENODE-036 through GENODE-041 desktop run.

- [Intern guide](design-doc/01-intern-guide-to-atlas-desktop-and-session-restoration.md)
- [Implementation diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Changelog](changelog.md)

- [Illustrated technical report](design-doc/02-restoring-the-atlas-desktop-across-a-cold-boot-on-sculpt.md)
- [Test observations](sources/guest.txt)

## Result

The launcher, package review and saved workspace passed the host fixture and two cold boots. Nine services returned with saved geometry and visibility.
