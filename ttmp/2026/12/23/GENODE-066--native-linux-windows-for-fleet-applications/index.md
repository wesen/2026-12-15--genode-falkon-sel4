---
Title: Native Linux windows for Fleet applications
Ticket: GENODE-066
Status: active
Topics:
    - linux
    - blink
    - v8
    - sandbox
DocType: index
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Compile the renderer of the Fleet desktop for Linux and open each application as a sandboxed process with an ordinary X11 window."
LastUpdated: 2026-12-23T21:45:00-05:00
WhatFor: ""
WhenToUse: ""
---

# Native Linux windows for Fleet applications

## Overview

GENODE-065 runs the unchanged programs of the guest on Genode's Linux layer. This ticket goes the other way. It compiles our Blink renderer for Linux and leaves Genode out. The JavaScript of the applications, the manager and the workers stays the same.

The first version draws on the CPU. It has separate windows under the window manager of the host. Atlas and Tiles are not part of it yet.

- [Implementation diary](./reference/01-implementation-diary.md)
- Code: branch `genode-066-native`, worktree `/home/manuel/code/others/sculpt-lab/g66`, directories `repos/gems/experiments/blink/linux` and `host/native.mjs`

## Scripts

| Script | Purpose |
| --- | --- |
| `01-configure.sh` | Prepare the Chromium tree and generate the Linux build |
| `02-compiler-files.py`, `03-source-files.py`, `04-send.sh` | Copy the compiler and the needed sources to another machine |
| `05-build.sh` | Compile there, inside the files of this machine |
| `06-stub.cc`, `07-stub-test.sh` | Test the window program without Blink |
| `08-fetch.sh` | Fetch the library and link the programs |
| `10-rounds.sh` | Repeat the build while it makes progress |
| `09-desktop-test.sh` | Use Tasks under i3 on an invisible screen and measure |
| `11-isolation-test.sh` | Look at the sandbox from outside and crash one window |
| `12-hostile.cc`, `12-hostile-test.sh` | Attack the window program with a hostile application |
| `13-measure.sh` | Start times in five runs, drawing times in three window sizes |
| `14-early-end-test.sh` | End the launcher when a window or the screen fails at once |
| `15-trial-worker.cc` | Run the worker runtime in our own V8 without Blink |

![Five applications as native windows](./sources/screenshots/01-five-native-windows.png)

## Tasks

- [x] Configure the existing sources for Linux
- [x] Window program, sandbox, input and clipboard, tested with a stand-in
- [x] Compile Blink and run Tasks
- [ ] Filter for system calls, limit for memory
- [ ] Workers in our own V8, each in a process of its own
- [ ] Atlas and Tiles: combine the windows into one picture
