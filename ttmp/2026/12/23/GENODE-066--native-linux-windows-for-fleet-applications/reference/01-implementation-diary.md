---
Title: Implementation diary
Ticket: GENODE-066
Status: active
Topics:
    - linux
    - blink
    - v8
    - sandbox
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Chronological record of the native Linux windows for Fleet applications."
LastUpdated: 2026-12-23T21:45:00-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

## Goal

Show that a Fleet application can run in our own Blink directly on Linux, in a sandboxed process with a window of its own.

## Step 1: Window program and sandbox, tested without Blink

The renderer has a C interface of 15 functions and no Genode headers. Everything around it had to be written for Linux: a window, input, the clipboard and the connection to the worker. I tested this with a stand-in that implements the same 15 functions, while Blink was still compiling.

### Prompt Context

**User prompt (verbatim):** "ok, I want you to build the CPU only version first just to show that it works. How would atlas composite them though?"

**Assistant interpretation:** Build the first step that I had proposed: Tasks in a sandboxed Blink process with a separate window program, drawing on the CPU. Explain how the shell would combine windows.

**Inferred user intent:** Run the same JavaScript applications on Linux without Genode, with the isolation between applications that a process allows.

**Commit (code):** see `git log genode-066-native`.

### What I did

- Added `configure.py --linux` and a GN toolchain for the host.
- Wrote `display.cc` (window program), `app.cc` (Blink process), `wire.h` (messages) and `host/native.mjs` (launcher).
- Wrote a stand-in for Blink and tested the window program with it.

### Why

An application with its own X11 connection could read the keys typed into other windows. Therefore only the window program talks to the X server. An application receives a piece of memory for its picture and the input for its own window. This is also the division on Genode, where nitpicker owns the screen.

### What worked

- The Chromium tree configures for Linux without a change to its sources: 18,621 targets. The memory patches test `OS_GENODE`, and the compiled allocator calls `mmap`, `mprotect` and `madvise`.
- In the sandbox, the stand-in saw 2 processes, no network, no `/home` and no `DISPLAY`. It could not write to `/app`.
- Keys, a letter with umlaut, repeated keys, buttons, wheel, resizing, and the clipboard in both directions.
- Closing with Ctrl+Q left no process behind.

### What didn't work

- `bwrap: Can't create file at /service: Read-only file system`. The socket was added after `--remount-ro /`. Options apply in order, so it now comes first.
- The first test log lost lines. Two programs wrote to it without append mode.

### What I learned

- `F_SEAL_SHRINK` matters here. Without it, an application could shorten its picture while the window program reads it, which ends the window program with SIGBUS.

### What was tricky to build

- `paste` in the renderer expects the text at once, but X11 delivers it later. The Blink process waits for the answer and keeps other messages in a queue.
- After a resize there are two pictures. The old one stays visible until the first frame in the new size has arrived. A serial number tells them apart.

### What warrants a second pair of eyes

The checks in `Desk::damage` and `Wire::receive`. They read data from a process that is not trusted.

### What should be done in the future

A filter for system calls and a limit for memory.

### Code review instructions

Start with `wire.h`, then `Desk::open` and `Desk::damage` in `display.cc`. Run `scripts/07-stub-test.sh`.

### Technical details

The stand-in is `scripts/06-stub.cc`. Compile it together with `app.cc` instead of the Blink library.

## Step 2: Compile Blink for Linux and run the applications

Our renderer now runs natively. Tasks, Notebook, Files, Monitor and the developer console opened as separate windows under i3, each in a sandbox of its own. A task that I typed was stored by the real worker.

### Prompt Context

**User prompt (verbatim):** see Step 1.

**Assistant interpretation:** Finish the build and show that it works.

**Inferred user intent:** see Step 1.

**Commit (code):** e26d2cb (programs) and the commit after it (patches for the Linux build).

### What I did

- Compiled on uu (32 cores) inside a container that contains the compiler files of this machine. The first round of 18,835 steps took 12 minutes and 10 seconds and left few errors. Further rounds finished the rest. GENODE-060 needed 81 minutes with distcc.
- Linked `blink_app` on uu and fetched it.
- Tested under i3 on an invisible screen, looked at the sandbox from outside and crashed a window.

### Why

With distcc, this machine has to preprocess every file. With the whole build on uu, only the result crosses the slow connection.

### What worked

Two source files needed a change for Linux. Everything else compiled as it was.

| Measurement | Value |
|---|---|
| Tasks alone, 1596 x 978: private memory | 23.6 MiB |
| Five windows, 316 x 978: private memory of each | 16.1 to 19.6 MiB |
| Same: proportional share, with the program file | 28.4 to 33.4 MiB |
| Drawing Tasks at 1596 x 957, first run | 2 to 6 ms, then 0.6 to 5.8 ms to compare and copy |
| Five windows visible, with the build of the packages | 2.3 s (one run, see Step 3) |
| Processor time of an idle window | 10 to 50 ms in 5 s |

From outside, a window has its own network, process, file, user and IPC namespace, no privileges and no connection to X11. After `SIGSEGV` in Tasks, the four other processes continued, and the manager started Tasks again. All 37 tests of the host environment pass. The generated configuration for Genode is the same as before.

### What didn't work

- The reduced copy of the sources lacked files: names with `@`, which Ninja prints in quotes, `.c` files that other files include, JSON files and TypeScript libraries. `03-source-files.py` now covers them.
- `fcstat.c: storage size of 'buf' isn't known`. The Fontconfig configuration in the archive was generated for Genode's libc.
- `'ioctl' was not declared in this scope` in the sound output.
- `cert.h: No such file or directory`. Fixed with `use_nss_certs = false`.
- `error opening thin archive member`. `libdocument.a` only refers to object files, so the link has to run on uu.
- The first typed task lost its first word. My click was below the input field, and the page received the letters as shortcuts. The stand-in had received every key. With the correct position, the whole text arrives.
- The first pictures contained the address of this host, because i3 converted my configuration and added its status bar. They are deleted.

### What I learned

- The first run showed 79.6 MiB of private dirty memory. This included the program file, which had just been written. The next run showed 23.6 MiB.
- Paths of Unix sockets are limited to 107 characters. i3 silently created its socket under the shortened name.

### What was tricky to build

The page faults and pools for Genode are inactive here, so the similar size of the windows says nothing about that code.

### What warrants a second pair of eyes

`fleet.mjs` runs all workers in one Node process with the rights of the user. The sandbox covers windows only.

### What should be done in the future

- A filter for system calls and a limit for memory.
- Workers in our own V8, each in its own sandbox.
- Atlas and Tiles in one window.
- A test on a real display.

### Code review instructions

From the checkout: `scripts/09-desktop-test.sh . OUTPUT tasks,files`, then `scripts/11-isolation-test.sh . LOG`.

### Technical details

- Engine: Blink and V8 from source, Chromium 122.0.6261.171 as in the guest, GCC 13.3, `-O2`. Arguments in `sources/args.gn`. Workers: Node 24.18 from its package.
- Kept here: `g66/build` (1.0 GB, the runnable program is in `build/blink/linux/desktop`).
- Kept on uu: `~/genode-066` (6.0 GB, sources, compiler and objects). With it, a change to `document.cc` compiles without a full build. Remove it when no further Blink change is planned for this ticket.
- Removed: test logs, the stand-in, comparison builds.

## Step 3: Attack the window program, measure again and write the report

While I collected evidence for the report, two checks were missing: what a hostile application can do to the window program, and measurements from more than one run. The first check found a real fault. The clean-up found another one.

### Prompt Context

**User prompt (verbatim):** "write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill). Commit and push the bsidian vault when done (go-go-parc vault)."

**Assistant interpretation:** Describe the native windows in a report, with evidence that supports each statement, and publish it in the vault.

**Inferred user intent:** Keep the knowledge from this work in a form that can be read later without the code.

**Commit (code):** 4ebe382, bd52229, f423fca

### What I did

- Wrote a hostile application with five attacks, and typed into a second window at the same time.
- Measured the start in five runs each, and drawing at three window sizes up to 3840 x 2160.
- Limited `Desk::messages` to 16 messages per turn.
- Closed the server of a window together with the window, and moved the removal of the temporary folder to the exit handler.
- Repeated the stand-in test, the isolation test, the five windows under i3 and the 37 host tests.

### Why

The sandbox leaves the socket to `display` open on purpose. Until now, nothing had tested the program at its other end.

### What worked

| Measurement | Result |
|---|---|
| Start of Tasks, five runs | median 2269 ms, 2256 to 2547 |
| Start of five windows, five runs | median 2615 ms, 2519 to 2802 |
| Building the packages and the page alone | 1460 to 1638 ms |
| Key press at 1600 x 1000 | 3.3 to 3.7 ms drawing, 0.9 to 1.0 ms compare and copy |
| Key press at 3840 x 2160 | 12.3 to 12.9 ms drawing, 5.8 to 5.9 ms compare and copy |

### What didn't work

- `keys that arrived within the second: 0 of 10` while an application sent messages without a pause. The loop in `messages()` never returned.
- `display does not end` in every case of the first series. This was a mistake in the test: `xclip` had inherited the write end of the command pipe. The flood was the only case with a fault in `display` too. The result of this first series is in `sources/hostile-test-before.txt`.
- A `native.mjs` from 21:35 was still running at 23:12. It came from my first stand-in test, in which the sandbox could not start. The server for the window kept Node alive, and `SIGTERM` was ignored because `ended` was already set.
- An uncaught error left `/tmp/fleet-*` behind.

### What I learned

- One run of the isolation test reported 870 ms for five windows. Ten other runs took 2.3 to 3.2 s. I did not find the cause. The evidence file now contains a later run.
- Files needs Indexer and Notebook, so the manager starts them without being asked.

### What was tricky to build

`poll` reports a socket as long as messages remain, so the limit needs no list of unfinished windows.

### What warrants a second pair of eyes

The socket between a window and its worker in `native.mjs` has not been attacked. A hostile window can send many requests at once there.

### What should be done in the future

- Draw and compare only the changed area. At 3840 x 2160 one frame takes longer than 16.7 ms.
- Build the packages in advance.
- `blink_app` polls every 50 ms, which limits animations to about 20 frames per second.

### Code review instructions

`scripts/12-hostile-test.sh . DIRECTORY` and `scripts/14-early-end-test.sh . DIRECTORY` from the checkout. Start with `Desk::messages` in `display.cc` and `forget` in `native.mjs`.

### Technical details

- Engine: the same Blink build as in Step 2. Only `display` was compiled again. Workers: Node.
- The machine was in use by other programs during all measurements.
- Not changed: `~/genode-066` on uu, kept as described in Step 2.
