---
Title: A working JavaScript desktop on Sculpt
Ticket: GENODE-035
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Seven cooperating JavaScript applications on Fleet and Atlas
LastUpdated: 2026-12-18T21:16:59.43369316-05:00
WhatFor: ""
WhenToUse: ""
---

# A working JavaScript desktop on Sculpt

## Overview

Run Notebook, Tasks, Files, Monitor, Web, Indexer and Console together under Fleet on base-hw. Verify persistence, search, guest inspection and controlled live deployment.

- [Intern guide](design-doc/01-building-seven-cooperating-applications-on-genode-with-fleet-and-atlas.md)
- [Detailed diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Changelog](changelog.md)

- [Illustrated report](design-doc/02-seven-javascript-applications-on-sculpt-from-autosave-to-live-deployment.md)
- [Local Firefox gallery](sources/gallery.html)
- [Two-boot transcript](sources/evidence.txt)
- [Resource measurements](sources/measurements.txt)

## Qualification

The live desktop uses the desk35 guest, the demo35 writable overlay and the private socket at ../desk35.operator relative to the source root. The host HTTP summary is at http://127.0.0.1:8082/. Files enumerates the records component's mounted directories. Monitor covers Fleet children and application RPC. Notebook shows the top eight ranked matches and handles short text. Release activation assumes trusted local packages.

The initial, live verification and cold recovery checks all passed in phases. The report and scripts explain the exact input sequence. The generated image, writable disk and raw serial output stay under ignored sources/local. The public source overlay is wesen/sculpt-lab commit 4e78f03. The report and all nine screenshots were pushed to go-go-golems/go-go-parc at 8733e09.
