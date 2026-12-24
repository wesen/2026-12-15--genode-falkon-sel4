---
Title: Implementation diary
Ticket: GENODE-068
Status: active
Topics:
    - linux
    - blink
    - x11
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/blink/linux-patches/skia/BUILD.gn.patch
      Note: Cause and fix of the crash
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/blink/linux/desk.h
      Note: Common part of both modes
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/blink/linux/desktop.h
      Note: The desktop mode of display
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/blink/linux/scene.h
      Note: Parser and visible parts
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/host/native.mjs
      Note: Starts the shell and the applications
ExternalSources: []
Summary: Atlas and Tiles on Linux as one X11 window over the Fleet applications, step by step, with a crash that came from text drawing.
LastUpdated: 2026-12-23T23:32:38.897822623-05:00
WhatFor: ""
WhenToUse: ""
---

# Diary

Code: local branch `genode-066-native` in `/home/manuel/code/others/sculpt-lab/g66`. Paths are relative to `repos/gems/experiments`. The engine is Chromium 122.0.6261.171 with V8 12.2.281.28, both compiled from source with GCC 13.

## Step 1: Scenes, and a window program in two parts

The desktop needs a program that joins pictures of different sandboxes according to a text written by a third sandbox, the shell. I began with the parts that can be tested without a screen: the parser of that text and the calculation of what is visible.

### Prompt Context

**User prompt (verbatim):** see GENODE-067, Step 1. The request covers both tickets.

**Assistant interpretation:** The unchanged shell document of the guest runs in a window of its own. `display` places the applications where the shell says. Alt takes the place of Super.

**Inferred user intent:** Use Atlas and Tiles with the same applications on Linux.

**Commit (code):** 6c9cc5f, "Divide the window program and add scenes"

### What I did

- `blink/linux/scene.h`: parser and visible rectangles. `test-scene.cc` compares 20,000 random scenes with a grid that is painted cell by cell, and parses 100,000 damaged texts under the address and undefined-behaviour sanitizers.
- `display.cc` divided into `desk.h` (clients, pictures, clipboard) and `windows.h` (one X11 window for each application).

### Why

A wrong parser would be reachable from the shell's sandbox. It is the only new code in the trusted program that reads free text.

### What worked

- All random scenes agree with the grid. A fault that I planted in the subtraction of rectangles was found.
- The window tests of GENODE-067 give the same results after the division.

### What didn't work

Nothing new failed in this step.

### What I learned

The guest's parser accepts only the layout that the shells produce. The same strictness is enough here, and it makes the test simple.

### What was tricky to build

Order. Scenes are written back to front, but visibility is calculated front to back, because each layer covers the rest.

### What warrants a second pair of eyes

`Scene::parse`: limits for the number of layers and for coordinates.

### What should be done in the future

Nothing for this part.

### Code review instructions

Start with `scene.h`, then `the command in the first line of `test-scene.cc`.

### Technical details

Layer 0 of a scene shows the shell's own picture at the same place on the screen. Menus and the palette are such layers in front of applications.

## Step 2: The shell on the screen

`native.mjs --desktop` starts the shell as client 0 of `display`. Tiles appeared on the first run that got far enough. Four faults had to be removed before, three of them in my own code.

### Prompt Context

**User prompt (verbatim):** see GENODE-067, Step 1.

**Assistant interpretation:** Phases 3 and 4 of the guide.

**Inferred user intent:** The same.

### What I did

- `blink/linux/desktop.h`: window list, scenes, composition, focus, buttons, keys with Alt.
- `blink/linux/app.cc --shell`, new messages in `wire.h`, `host/native.mjs --desktop`, `components()` in `host/fleet.mjs`.
- `scripts/desktop.sh` and `01-look.sh` for runs on an invisible screen.

### Why

The shell runs in a sandbox like every application. It must not be able to see the content of the applications, so only `display` joins the pictures.

### What worked

- Tiles with five applications is complete after 1.4 to 3.3 s, together with all processes.
- The limit for restarts worked before anything else did: "The shell ends again and again.", exit code 1.

### What didn't work

- `FLEET_STRICT=1` ended the shell with `forbidden system call 138` (`fstatfs`), then 257 (`openat` for writing), then 72 (`fcntl`). All three come from fontconfig. The applications use two fonts and never reached this code. The first and third are allowed now, the second is refused with an error. An `strace` run without the strict mode then showed that nothing else is refused.
- Alt+Space did nothing. `Desktop::event` had no case for `KeyPress`, so the finished function `key()` was never called.
- One run had no control groups: `EBUSY: resource busy or locked, write`. A group can only pass its limits on when it contains no process, and a build program of the launcher had started in it. `host/groups.mjs` now moves all processes and tries again.
- Alt+W ended the shell with signal 11. See Step 3.

### What I learned

A strict mode that names one call at a time is slow for finding many. One `strace` that is filtered for `EPERM` names all of them.

### What was tricky to build

A changed scene and a changed picture arrive independently. `display` keeps the picture of a window that has already changed or ended until the shell has answered with a new scene.

### What warrants a second pair of eyes

`Desktop::present` and `Desktop::key`: whether an application can get input that is meant for another one.

### What should be done in the future

See Step 4 for the tests of use.

### Code review instructions

Read `wire.h`, then `desktop.h` from `announce` to `present`. Run `scripts/01-look.sh CHECKOUT DIRECTORY`.

### Technical details

`FLEET_STRICT=1 node host/native.mjs --desktop --demo` ends a program at the first call outside its list.
## Step 3: A crash on Alt+W, and a remainder that was wrong

Alt+W ended the shell with signal 11. The cause was not in the desktop code. GCC had used MMX registers in Skia without `emms`, and after every repaint the next `fprem` returned `NaN`. The fault had been in this build since GENODE-066 and had also spoiled gradients.

### Prompt Context

**User prompt (verbatim):** "once you figure out the crash,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).      
 Commit and push the bsidian vault when done (go-go-parc vault)."

Followed by "that sounds pretty interesting..." and later: "once done with it all,  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill).      
 Commit and push the bsidian vault when done (go-go-parc vault).    about the entire linux port."

**Assistant interpretation:** An article about the crash now, and a report about the whole port at the end.

**Inferred user intent:** The cause is of interest beyond this project.

**Commit (code):** 85e6c55, "Compile Skia without MMX registers in the Linux build"

### What I did

- `desk.h` reports how a client has ended: `display: the shell ended by itself with status 139`.
- A temporary copy of `app.cc` with a signal handler and a program with symbols on `uu`: `rip=0x256da87` is `v8::internal::DoubleToRadixCString`.
- The handler printed the x87 state: `status=3841 tags=9f`, a stack fault with six occupied registers.
- A probe after each call into Blink: only `blink_paint` leaves occupied registers, in every window.
- `linux-patches/skia/BUILD.gn.patch` with `-mno-mmx`. 1,006 build steps in 93 s on `uu`.
- `scripts/02-mmx-check.sh`, `03-mmx-in-program.py`, `05-x87-after-mmx.c`. The article is in the vault under `Research/2026/12/24`.

### Why

`emms` after `blink_paint` would have hidden the symptom and left functions that break the calling convention.

### What worked

- `5.5 % 2` in four processes before: `1.5 NaN NaN NaN 1.5 1.5` and three times `1.5 NaN 1.5 1.5 1.5 1.5`. After: six times `1.5`.
- Ten changes between Atlas and Tiles in a row end no process.
- The program for Genode, GCC 14.2.0, has none of these places.

### What didn't work

- `strace -p` and other debuggers cannot attach (`ptrace_scope` is 1).
- `backtrace_symbols_fd` printed nothing, because it calls `writev`, which the filter refuses. `backtrace` did not return from the handler either. I did not look for the reason.
- `addr2line` without addresses waits for input. My command hung until its limit, and I stopped it.
- The first MMX check reported "0 functions" in 10,962 files. It looked for the signature of GCC, which `-fno-ident` removes. With a control file it finds three.

### What I learned

The wrong gradients were in all pictures since GENODE-066, also in the published one. I had taken the plain cyan for the design.

### What was tricky to build

The fault repairs itself. The first wrong remainder releases two registers, and the next one is right.

### What warrants a second pair of eyes

Video decoders in the program use MMX by hand and execute `emms` once per frame. I did not check that, because no window plays video.

### What should be done in the future

- Compare pictures of the Linux build with pictures of the guest automatically.
- Report the case to GCC with a small example. Bug 44578 describes the same class.

### Code review instructions

Run `gcc -O2 scripts/05-x87-after-mmx.c -o /tmp/x && /tmp/x`, then `scripts/02-mmx-check.sh uu` from the checkout.

### Technical details

`sources/results.txt` has the outputs, `sources/images/07-gradients-before-and-after.png` the pictures.

## Step 4: Using it, and attacking it

With the crash gone, I tested the desktop as a person would use it, and then with a shell that breaks every rule I could think of. The only fault found in this step was the slow drawing of Atlas.

### Prompt Context

**User prompt (verbatim):** see GENODE-067, Step 1.

**Assistant interpretation:** Phases 4 to 6 of the guide.

**Inferred user intent:** The same.

**Commit (code):** 4ffe0b7, "Add Atlas and Tiles on Linux: native.mjs --desktop", and 5783930, "Atlas on Linux: draw the background once, and describe the desktop mode"

### What I did

- `scripts/04-use.sh`: type a task, change the shell ten times, crash the shell, Alt+Q, another size of the outer window, close it.
- `scripts/06-atlas.sh`: move, resize, start from the menu, focus, a button held outside of the window, the clipboard, a crash, Ctrl+Q.
- `scripts/07-hostile-shell.sh`: seven hostile shells, and an application that acts as a shell.
- `scripts/08-latency.sh`: time from an input event to the first changed pixel.
- A canvas for the background of Atlas.

### Why

The shell decides about focus and places. If it can end or block `display`, one fault in a large React program ends all applications.

### What worked

- All 13 checks of use. Applications keep their processes when the shell changes or crashes.
- 24 wrong scenes, 3,000 size requests, 17,406 scenes in five seconds, 4,800 unread messages: `display` continues, the neighbour gets all keys, and its place on the screen does not change.
- Typing: median 6.7 ms in Tiles and 4.8 ms in Atlas, 9.0 ms in a separate window. The desktop costs no measurable extra time.

### What didn't work

- Moving a window in Atlas took 45 to 60 ms. A trial without the two gradients of the background took 7.4 ms, and 3.4 instead of 40.9 ms for the drawing. With the canvas it takes 8.9 ms.
- The first version of the canvas changed nothing, because `main` still drew its gradients below it. The second had no effect in the launcher, because Tiles uses the same attribute `data-ground` for a setting and overwrote it.
- Three roles of the hostile shell tested less than they said: sizes that the parser refuses, a paste that nobody reported, and a deaf shell that got no messages. I corrected them and ran them again.
- My resize test missed the corner by two pixels, because the picture I measured was scaled.
- Two invisible screens stayed after runs that I had cut off with `head`. I ended them by their numbers.

### What I learned

Blink draws a whole page for each change here. The cost of a frame depends on what is on the page, not on what has changed.

### What was tricky to build

Measurements on a busy machine. The load was between 6 and 11 on 8 cores, from other work. The comparison of the background used runs that followed each other directly.

### What warrants a second pair of eyes

The canvas prints `canvas_performance_monitor.cc(174)] Check failed` once. It belongs to a statistic of Chromium that expects its message loop. I saw no other effect.

### What should be done in the future

- Try the canvas in the guest. Only `native.mjs` asks for it so far (`data-backdrop=canvas`).
- Use the desktop on a real display.

### Code review instructions

`scripts/04-use.sh CHECKOUT DIRECTORY` and `scripts/06-atlas.sh CHECKOUT DIRECTORY` print one line for each check and store pictures.

### Technical details

Regression round after the last change: 37 application tests with processes in strict mode, 14 attacks, 2 tests of `Fleet`, scenes, 5 hostile windows, the window test and the early-end test of GENODE-067. All passed.

## Step 5: The report about the whole port, and the cleanup

The report covers GENODE-065 to GENODE-068 as one system. Afterwards I removed the temporary files on both machines and ran the desktop once more.

### Prompt Context

**User prompt:** see Step 3, the second request

**Assistant interpretation:** One article that needs no knowledge of the earlier ones and refers to them for details.

**Inferred user intent:** see Step 3

**Commit (vault):** add0ec7, "Add project report about the Linux port of Fleet, Atlas and Tiles". The article about the crash is c3d3000. Both are pushed.

### What I did

- `scripts/09-snapshot.sh`: processes and memory of the desktop with six applications.
- `scripts/10-crash-and-x87.patch`: the changes to `app.cc` that found the crash.
- Checked the statements of the report against the code before the commit.

### Why

The number of processes and their memory together had not been measured before.

### What worked

- 44 processes and about 170 MiB. 14 of the processes are programs in a sandbox, 28 belong to `bwrap`, and two are Node and `display`.
- `scripts/04-use.sh` passes all seven checks after the cleanup.

### What didn't work

`docmgr doctor --ticket GENODE-068` did not end within 60 seconds. I stopped it and checked the two documents with `docmgr validate frontmatter`, which reported no fault.

### What I learned

The group of the launcher shows about 15 MiB, although Node alone has 23 MiB of private memory. The kernel charged a part of it before the group existed.

### What was tricky to build

N/A

### What warrants a second pair of eyes

The report says that no application code runs in a trusted process. This is true for `native.mjs`. `dev.mjs`, the version for development in a browser, still uses contexts in Node.

### What should be done in the future

See the open tasks.

### Code review instructions

Start with `node native.mjs --desktop --demo` in `/home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/host`.

### Technical details

| Place | Removed | Kept |
|---|---|---|
| This machine, temporary folder | 285 MiB: runs, pictures, a diagnostic `blink_app` | nothing |
| `uu`, `~/genode-066` | 156 MiB: diagnostic source and program | 5.9 GiB: sources, object files and compiler, needed to link again |
| `g66/build` | nothing | 1.1 GiB: the program files that `native.mjs` starts, and the prepared tree |

The free space on this machine was 155 GiB before and after, because the removed files were small. Nothing has to be built again to start the desktop. The diagnostic program needs the patch and one link step. `~/genode-066` on `uu` can be removed when no further change to Blink is planned. A full build there took 12 minutes.

Engine of all runs: compiled from source, Chromium 122.0.6261.171 with V8 12.2.281.28 and GCC 13.3. Node 24.18 is a package and runs only the launcher.

## Step 6: Pull request

The branch `genode-066-native` is on `wesen/genode-sculpt` as pull request 2 against `sculpt-source`. A last run of all tests before it found a test that could not run in strict mode.

### Prompt Context

**User prompt (verbatim):** "PR"

**Assistant interpretation:** Push the code branch and open a pull request in the private fork.

**Inferred user intent:** Review and merge the Linux version.

**Commit (code):** 6169fc3, "Let the attack tests run in strict mode"

### What I did

- Ran the attacks with `FLEET_STRICT=1`, which I had not done before in this form.
- `processes()` accepts `strict` as a parameter. Only the hostile program runs without it.

### Why

In strict mode, the hostile program ended at its first forbidden call (257, `openat`). It could not report the ten others. The protection had worked, and the test had not.

### What worked

14 attacks pass with and without strict mode, 39 application tests with processes, scenes, and `tsc`.

### What didn't work

`no line with "start a process" in …`, three times out of three in strict mode and never without it.

### What I learned

N/A

### What was tricky to build

N/A

### What warrants a second pair of eyes

The changes in `desktop_shell/ui` also reach the guest. No image was built from this branch.

### What should be done in the future

Build a guest image from the branch before or after the merge.

### Code review instructions

https://github.com/wesen/genode-sculpt/pull/2

### Technical details

N/A

## Step 7: Review of the pull request

An automatic review found two faults. Both let the text of an application act on a trusted program. Both were real, and both are fixed.

### Prompt Context

**User prompt (verbatim):** "https://github.com/wesen/genode-sculpt/pull/2Address code review comments"

**Assistant interpretation:** Check each finding, fix what is right, and answer in the pull request.

**Inferred user intent:** Merge the pull request soon.

**Commit (code):** see the pull request: "Answer a malformed database request, and keep titles within their command" and "Keep sending in the attack with two open requests"

### What I did

- A database request that is not JSON gets `{"error":"database"}`, also with contexts in Node.
- `tell` in `native.mjs` sends all commands to `display` and removes control characters from the line.
- Two tests in `test-fleet.mjs`, and `scripts/11-title-with-a-command.sh` for the complete desktop.

### Why

The first fault came with this branch. The base handled the same request as a failure of one application.

### What worked

Before: the host ended with a `SyntaxError`, and the title `Tasks\nclose 0\nclose 1` ended the desktop. After: both continue, and the window is named `Tasks·close 0·close 1`.

### What didn't work

- Three test suites at the same time brought the load to 20 on 8 cores, and two tests failed.
- "two requests" had a race of its own. The first request could be answered before the second was sent.
- "Atlas shows a window in the size it opened with" failed in 3 of 5 runs with the new code and in 1 of 5 with the old code, and in 0 of 9 on the base branch. A forced order showed that the base has the fault as well: two presses of Alt+W in a row leave Files with 633 × 497 instead of 800 × 768.

### What I learned

- The size was right after 6 ms or never. Waiting longer would have hidden nothing and explained nothing.
- An unhandled rejection in the code of an application still ends the host with contexts. The base does this too. Separate processes do not.

### What was tricky to build

N/A

### What warrants a second pair of eyes

`switch.js` treats a window as settled when the list shows the size that Atlas wants. A request of Tiles that is still on its way then counts as a choice of the person.

### What should be done in the future

- Correct this in `switch.js`, with a test that delays the size request. The file is shared with the guest, so a guest image has to be tested too.
- Handle rejections of applications in `dev.mjs`.

### Code review instructions

`node --test test-fleet.mjs` in `host`, then `scripts/11-title-with-a-command.sh CHECKOUT`.

### Technical details

N/A

## Step 8: Window sizes after fast changes of the shell

The fault that step 7 had found in `switch.js` is fixed in a pull request of its own. The switch now records a chosen size when Atlas asks for it, and no longer guesses from the list of windows.

### Prompt Context

**User prompt (verbatim):** "ok, both are merged.  push to main for the commit"

**Assistant interpretation:** Push the diary commit to `main` of the ticket repository, and correct the fault with Alt+W as proposed before.

**Inferred user intent:** Finish the open points of the Linux version.

**Commit (code):** branch `shell-switch-size`, https://github.com/wesen/genode-sculpt/pull/3

### What I did

- A test in `host/test.mjs` that delays the size requests, then the change in `switch.js`.
- `scripts/12-fast-changes.sh` presses Alt+W twice in the real desktop.

### Why

Atlas sends a size only when a person has resized a window. The request is therefore the reliable sign of a choice. The list also shows sizes that Tiles had asked for earlier.

### What worked

Two presses without a pause: 800 × 768 in 6 of 6 rounds, before in 0 of 6. All suites pass with contexts and with processes, 42 each.

### What didn't work

- The first version of the test counted visible windows only, and Atlas covers some. It failed with the old and with the new code.
- `desktop_shell/ui/test.mjs` failed on a file in `dist` from another build variant. It passes on a fresh build.

### What I learned

N/A

### What was tricky to build

N/A

### What warrants a second pair of eyes

Atlas now also asks for sizes that the windows already have. In the guest, `atlas.cc` passes this on to `wm`.

### What should be done in the future

Try fast changes in a guest image.

### Code review instructions

`scripts/12-fast-changes.sh CHECKOUT`, about 20 seconds.

### Technical details

N/A
