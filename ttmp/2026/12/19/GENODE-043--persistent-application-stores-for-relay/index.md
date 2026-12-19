---
Title: Persistent application stores for Relay
Ticket: GENODE-043
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Implement the private document, file and asset operations used by the Relay workbench on Sculpt.
LastUpdated: 2026-12-19T14:14:15.960514565-05:00
WhatFor: Follow a Relay document into SQLite and test restoration.
WhenToUse: When working on Relay persistence or Studio database operations.
---

# Persistent application stores for Relay

Provide persistent private documents, queries, revisioned exports and image assets to the Relay workbench. Exercise the existing JavaScript serializers and a file-backed SQLite connection before verifying the integrated guest.

- [Intern guide](design-doc/01-intern-guide-to-persistent-application-stores-for-relay.md)
- [Implementation diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Changelog](changelog.md)
- [Illustrated project report](design-doc/02-restoring-relay-conversations-through-private-sqlite-stores-on-sculpt.md)
