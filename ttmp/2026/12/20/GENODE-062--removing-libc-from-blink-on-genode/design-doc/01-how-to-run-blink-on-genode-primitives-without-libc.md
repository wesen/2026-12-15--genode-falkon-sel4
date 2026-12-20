---
Title: How to run Blink on Genode primitives without libc
Ticket: GENODE-062
Status: active
Topics:
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/pool/pool.cc
      Note: Existing native PartitionAlloc backing
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/renderer/document.cc
      Note: Blink initialization and local document lifecycle
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/blink/src/app/blink_window/main.cc
      Note: Current bootstrap and GUI event ownership
    - Path: abs:///home/manuel/code/others/sculpt-lab/source/repos/gems/experiments/workspace/studio/fleet/policy.js
      Note: Actual labels and UI and worker boundaries
    - Path: repo://ttmp/2026/12/20/GENODE-062--removing-libc-from-blink-on-genode/scripts/01-dependencies.py
      Note: Recover the actual loader and audit each ELF edge
    - Path: repo://ttmp/2026/12/20/GENODE-062--removing-libc-from-blink-on-genode/scripts/probe/src/app/native62/main.cc
      Note: Minimal component with ROMs and Timer
ExternalSources: []
Summary: "How to remove libc from the local packaged Blink renderer one dependency at a time."
LastUpdated: 2026-12-20T15:45:04.613490968-05:00
WhatFor: "Trace the current Genode services and design the next isolated implementation change."
WhenToUse: "Before changing the browser build, resource paths or component runtime."
---

# How to run Blink on Genode primitives without libc

A packaged Tasks window runs a local copy of the Blink rendering engine and a JavaScript engine. The first independent change worth testing is to remove the window’s unused-looking NSS link. Then move the resource readers onto Genode ROM sessions. Keep libc responsible for process startup while the libraries, allocator and threading code still require it. Move the component entrypoint last.

The [dependency inventory](../sources/dependencies.txt) is based on the actual desktop image. A separate [native probe](../scripts/probe/src/app/native62/main.cc) reached a Timer callback in the Tasks UI slot with five ROM attachments and just `ld.lib.so`. It tests the native platform boundary. The Blink renderer still uses libc.
