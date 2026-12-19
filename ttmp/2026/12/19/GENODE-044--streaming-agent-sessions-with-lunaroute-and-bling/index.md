---
Title: Streaming agent sessions with LunaRoute and Bling
Ticket: GENODE-044
Status: complete
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Relay streaming, model selection and tool completion on a single guest connection.
LastUpdated: 2026-12-19T14:14:45.611999196-05:00
WhatFor: ""
WhenToUse: ""
---

# Streaming agent sessions with LunaRoute and Bling

## Overview

Trace a Relay message from the native Blink guest to the host Pi client. Preserve model choice, live events, tool callbacks and cancellation without exposing host credentials.

- [Intern guide](design-doc/01-intern-guide-to-streaming-agent-sessions-with-lunaroute-and-bling.md)
- [Implementation diary](reference/01-implementation-diary.md)
- [Tasks](tasks.md)
- [Changelog](changelog.md)

## Results

- [Complete illustrated project report](design-doc/02-streaming-a-model-response-into-relay-on-sculpt.md)
- [Sanitized host measurements](sources/host-checks.jsonl)
- [Guest observations](sources/guest-observations.json)
- [Browser controls](sources/browser-checks.jsonl)
- [Final image fixture](sources/image-check.jsonl)

The native guest used all three selected providers. Bling's Qwen4 requested a statistics widget and consumed its result. The live model client runs on the Linux host with authorization from the isolated Sculpt vault. The guest screenshot records the earlier image transport. The final image adjustment is covered by a host Chrome fixture.
