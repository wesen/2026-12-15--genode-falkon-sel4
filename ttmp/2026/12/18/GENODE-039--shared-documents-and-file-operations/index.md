---
Title: Shared documents and file operations
Ticket: GENODE-039
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Persistent text shared between guest applications
LastUpdated: 2026-12-18T21:51:54.420656717-05:00
WhatFor: ""
WhenToUse: ""
---

# Shared documents and file operations

## Overview

Implement a bounded filesystem API, text editing, host transfers and application associations in Files and Notebook.

- [Intern guide](design-doc/01-intern-guide-to-shared-documents-and-file-operations.md)
- [Implementation diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Changelog](changelog.md)
- [Technical report](design-doc/02-sharing-editable-documents-between-two-v8-services-on-sculpt.md)
- [Guest Files](sources/genode-039-files.png) and [Notebook](sources/genode-039-notebook.png)
- [Initial guest check](sources/guest-initial.txt) and [cold boot](sources/guest-recover.txt)

## Result

Files and Notebook share bounded UTF-8 documents through Records. Studio imports and exports them using the developer socket. The integrated base-hw guest preserved the complete 180-byte edited Markdown body through a cold boot. The tests cover a controlled restart with one storage writer.
