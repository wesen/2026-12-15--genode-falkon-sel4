---
Title: Live Sculpt components in Atlas
Ticket: GENODE-020
Status: active
Topics:
    - genode
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Inspecting Sculpt routes and counters inside the Atlas desktop."
LastUpdated: 2026-12-18T17:33:10.182075079-05:00
WhatFor: "Review component inspection and the USB boot trials."
WhenToUse: "When extending or reproducing the component view."
---

# Live Sculpt components in Atlas

Run `~/code/others/sculpt-lab/try-atlas`, press F12 and choose **Components** in the taskbar. The selected component uses the providers on its left and serves clients on its right. Click a neighbor to follow a route or type a name and press Enter. Escape restores application focus. F12 still reaches the original Sculpt administrative surface.

![The component inspector centered on wm](sources/view20-wm.png)

The panel shows direct dependencies from Sculpt's filtered runtime configuration. Edges indicate configured routes, not IPC activity. The displayed RAM and capabilities come from the protection domain's reported usage, which includes more than JavaScript. The inspector has no configuration controls.

## Evidence

- [Implementation diary](reference/01-implementation-diary.md) and [tasks](tasks.md).
- [Web](sources/view20-web.png), [Atlas](sources/view20-shell.png) and [desktop after Escape](sources/view20-closed.png).
- [Focus and application trace](sources/view20.serial) and [host checks and release hash](sources/verification.txt).

## Reproduce in the prepared lab

From `~/code/others/sculpt-lab/source`, use tmux for builds and guests. Use GENODE-019's `scripts/04-build.sh relink`, then `04-build.sh ui`, then `05-pack.sh`. Use `host` instead of `relink` if the desktop host build directory does not yet exist. Run this ticket's `scripts/01-refresh.sh` with a fresh monitor name. Once both applications are mounted, run `scripts/02-replay.sh` with the same name from a second terminal in the same directory. Send `quit` to the named guest via GENODE-006's `scripts/04-monitor.py` after inspection. Script arguments and captures appear in the diary.
