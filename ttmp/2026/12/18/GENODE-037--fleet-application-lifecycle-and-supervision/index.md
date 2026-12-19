---
Title: Fleet application lifecycle and supervision
Ticket: GENODE-037
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Fleet application lifecycle and supervision
LastUpdated: 2026-12-18T22:03:02.732659065-05:00
WhatFor: ""
WhenToUse: ""
---

# Fleet application lifecycle and supervision

## Overview

Fleet application lifecycle and supervision. This milestone belongs to the coordinated GENODE-036 through GENODE-041 desktop run.

- [Intern guide](design-doc/01-intern-guide-to-fleet-application-lifecycle-and-supervision.md)
- [Implementation diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Changelog](changelog.md)

- [Illustrated technical report](design-doc/02-starting-web-and-recovering-tasks-on-sculpt-with-a-javascript-supervisor.md)
- [Test observations](sources/guest.txt)

## Result

Web launched its providers in order. The first controlled Tasks exit triggered recovery in 319.226 ms. The second stopped the pair and uninstall was blocked by Web.
