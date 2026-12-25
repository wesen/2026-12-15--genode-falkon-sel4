---
Title: Running V8 and Blink on a kernel of your own
Ticket: GENODE-071
Status: active
Topics:
    - genode
    - v8
    - blink
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/blink/renderer/document.h
      Note: The interface to Blink
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/services/linux/worker.cc
      Note: A V8 worker as one Linux process
    - Path: repo://ttmp/2026/12/25/GENODE-071--porting-v8-and-blink-to-another-kernel/scripts/01-v8-minimal.cc
      Note: The smallest program around V8
    - Path: repo://ttmp/2026/12/25/GENODE-071--porting-v8-and-blink-to-another-kernel/scripts/02-blink-minimal.cc
      Note: The smallest program around Blink
    - Path: repo://ttmp/2026/12/25/GENODE-071--porting-v8-and-blink-to-another-kernel/scripts/07-build-on-host.sh
      Note: Build in a copy on uu.local
ExternalSources: []
Summary: What V8 and Blink ask of a kernel, measured, with an order of work, a comparison with Glimmung, and builds on uu.local.
LastUpdated: 2026-12-25T10:32:29.316084493-05:00
WhatFor: Porting our V8, Blink and SQLite setup to another kernel
WhenToUse: Before the first line of such a port
---

# Running V8 and Blink on a kernel of your own

This guide is for somebody who has a small kernel and wants to run our JavaScript engine and our HTML renderer on it. It says
what the two programs ask of a system, in which order to provide it, how to tell after each step that it works, and where the
code and the older reports are. The first reader is the agent that works on Glimmung, so section 6 compares its kernel with the
list. Everything else holds for any x86-64 kernel.

The numbers come from two test programs in this ticket, measured on 25 December 2026. Section 11 separates what was measured from
what is a proposal.

## 1. The result to start from

Both engines link into **one static file at a fixed address, without a system library and without a request for executable
memory**.

| Program | File | What it does | Own memory | Distinct system calls |
|---|---|---|---|---|
| `v8-static` | 23.3 MiB | runs a script without machine code made at run time, on one thread | 12 MiB for `1+1` | 21 |
| `blink-static` | 108.7 MiB | lays out and paints one page of HTML with JavaScript into memory | about 41 MiB plus 8 MiB of variables | 50 |

![The page that blink-static paints](../sources/screenshots/first-page.png)

So the port does not begin with a change to Chromium. It begins with a loader, some memory calls and a thread register. Run both
on Linux first and keep the results as the reference:

```bash
cd /home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/25/GENODE-071--porting-v8-and-blink-to-another-kernel
G=/home/manuel/code/others/sculpt-lab/g66
bash scripts/03-build.sh uu.local $G sources/local/run                       # links on uu.local, 15 s
bash scripts/04-measure.sh $G/build/blink/linux/desktop sources/local/run    # runs and traces them, 20 s
md5sum sources/local/run/blink-static.ppm                                    # 416f6612af39fb2d9a4e8699306e7f24
```

The checksum matters. Blink paints this page in software with two fonts that we supply, so your kernel must produce the same
bytes. A picture that is almost right means that something is wrong, for example the floating-point state (section 9).

## 2. The parts and their names

**V8** compiles and runs JavaScript. An *isolate* is one independent instance of it with a heap of its own. V8 has no main loop: the
program around it, the *embedder*, gives it scripts and decides when promises continue. Everything that V8 wants from the
operating system goes through the class `v8::base::OS` and through `v8::Platform`, which supplies tasks and a clock.

**Blink** turns HTML, CSS and scripts into a picture. It contains a V8 of its own. It also needs Chromium's base library, the
drawing library Skia, HarfBuzz and FreeType for text, and the memory allocator PartitionAlloc. We use it without the rest of the
browser: no network, no navigation, no second process, no graphics processor.

Our whole interface to Blink is the C header `blink/renderer/document.h`:

```c
int  blink_start(callbacks, html, length, icu_path, packs, width, height);
void blink_pump(void);                 /* run timers and tasks that are due */
int  blink_paint(raster);              /* 32 bits for each pixel, into your memory */
void blink_key(...), blink_button(...), blink_motion(...), blink_wheel(...), blink_resize(...);
void blink_state(topic, text, length); /* a message to the page */
```

It needs three files of data: `icudtl.dat` with the tables for languages and Unicode (10.2 MiB), and two packs with Blink's
built-in style sheets and texts (0.2 MiB). And it needs at least one font.

In our desktops each application has **two programs**: a worker with only V8, which holds the logic and the data, and a window with Blink,
which shows it. They exchange JSON. A third program owns SQLite. The programs share nothing else, which is why they fit a system
of isolated services.

## 3. What V8 asks for

The table is the replay of all memory calls of `v8-static` while it builds 300,000 objects (`scripts/05-memory-calls.py`).

| Request | How often | Typical size |
|---|---|---|
| Reserve addresses, without access | 222 | 508 KiB |
| Give back both ends of a reservation | 244 | 252 KiB |
| Make a reserved part readable and writable | 222 | 256 KiB |
| Make a written part read-only | 2 | 108 KiB |
| Make memory executable | **0** | |

The first three lines are one operation. V8 wants 256 KiB at an address that is a multiple of 256 KiB, because it finds the
header of a page by clearing the low bits of any pointer into it. Linux cannot promise an alignment, so V8 reserves almost twice as
much and returns the ends. **A kernel that can reserve with an alignment needs no partial release here.** The function to change is
`OS::Allocate` in `v8/src/base/platform/platform-posix.cc`, and our Genode patch does so in
[43 lines](https://github.com/wesen/genode-sculpt/blob/sculpt-source/repos/gems/experiments/native_html/v8-genode.patch). Take only that part of it. Its `Release` that does nothing and its `DecommitPages`
that writes zeros are workarounds for Genode's C library, and they waste memory.

Four more points:

- **Thread-local storage.** The compiler addresses it through the register FS: 360 bytes in V8, 812 in Blink. The kernel must let a
  program set the base of FS and must save it with the other registers. Without it the program fails before `main`.
- **Stack.** V8 assumes about 1 MiB and checks this limit itself. With a stack of 256 KiB an endless recursion ended in a
  segmentation fault. With `--stack-size=160` it became the JavaScript error "Maximum call stack size exceeded".
  Set the flag to at most two thirds of the real stack.
- **Threads.** `--single-threaded` together with `NewSingleThreadedDefaultPlatform()` needs none.
- **Time and random numbers.** A monotonic clock, and a source for `V8::SetEntropySource`.

Without a JIT compiler V8 only interprets, and WebAssembly is off. Pages can stay either writable or executable, never both.

## 4. What Blink asks for in addition

The numbers of small requests differ a little from run to run, because three threads take part.

| Request | Measured | Meaning for a kernel |
|---|---|---|
| Reserve 64 GiB of addresses | once, 32 GiB stay | PartitionAlloc makes two pools of 16 GiB. A reservation must cost no memory and count against no limit. For `target_os = "freebsd"` a pool has 256 MiB (`partition_alloc_constants.h`), and our Genode build uses that |
| Change access in pieces of 16 KiB | 82 times | the same call as for V8 |
| Forget contents, keep access | 14 times | `MADV_DONTNEED`: the pages go back to the kernel and read as zero later |
| Threads | 3 | two for tasks, one for timers and descriptors. With them come waiting and waking on an address (`futex`) |
| Files | `icudtl.dat`, `fonts.conf`, two fonts | everything else that it looks for may be missing. Program code can hold the packs already |
| Local time | 505 attempts to open `/etc/localtime` | the C library asks again each time while the file is missing. Answer without a disk |
| Processor time until the first picture | 0.07 to 0.1 s | on this workstation, for a small page |

Blink ran this page with a stack of 128 KiB. A real application nests deeper, so do not take that as a safe size.

GENODE-062 goes further than this list. Its guide names every place where Blink depends on a C library, in slices from A to H,
and says how to replace each one. You need it when you want to get rid of the library, not to get started.

## 5. Two ways to connect the programs to a kernel

The static files contain the GNU C library, and it executes Linux system calls. There are two ways to deal with that.

**A. A C library of your own.** Compile everything again against musl or another library whose lowest layer calls your kernel.
The result is clean. The price is a second toolchain, a C++ library that fits, and a full build before the first line runs. Alpine Linux
ships Chromium with musl, so it is possible. We have not done it.

**B. The kernel hands unknown calls back to the program.** The program registers one address at its start. When it executes a system call that the
kernel does not have, the kernel continues at this address, with the registers as they were and the address to return to in RCX. A small library there translates: `mmap` becomes your call for memory, `openat` of
`icudtl.dat` becomes a pointer to data in the program, everything unexpected prints its number and ends the program. The kernel learns one mechanism and no Linux
call. Linux has the same mechanism under the name Syscall User Dispatch.

**Recommendation: begin with B.** The programs of section 1 only have to be linked again, with this library and an entry point that registers it and
then jumps to `_start`. No file of the engines is compiled again. The trace from Linux says what comes next, and an error is
in your 21 translations and not in 18,835 newly compiled files. Move to A later, if the detour is noticeable or the library should go. After its start V8 makes few
calls, most of them for memory.

Two traps in B. The library must not use FS or the C library, because the first calls come before the program has set FS. And
it must leave the 128 bytes below the stack pointer alone, because compiled code keeps variables there without moving the pointer.

## 6. Glimmung compared with the list

Read in `book/kern/devloop` of `/home/manuel/code/wesen/2026-12-24--f12-os` on 25 December 2026. That kernel changes several times an hour, so look for
the names, not for line numbers.

| Need | Glimmung today | What is missing |
|---|---|---|
| Load a static file | `elf_load` accepts both files as they are (`scripts/08-loader-rules.py` applies its rules) | nothing |
| Share program pages | `page_of_file` maps read-only pages of a file directly: 22.8 MiB of V8 and 105.6 MiB of Blink are not copied | each *upload* is a file of its own. Several windows should start from one built-in file, as all scripts start from `js` |
| Bring the file in | a message has at most 4 MiB (`UCALL_TEXT`) | put it beside `js` in `progs.S`, or load it in pieces |
| Memory | `grow` moves the end of the heap, `proc_touch` supplies pages at the first touch | reserve with alignment, change access, forget, release. `grow` counts everything as promised at once, so 64 GiB are refused |
| Limit of 128 MiB | counts copied and promised pages, not shared ones | enough for a small page if reservations do not count |
| FS | not set, not saved | one call, and one register more at a change of program |
| Threads | one in each program | needed for Blink, not for V8 |
| Stack | 256 KiB | `--stack-size=160` for V8, more for Blink |
| Processor time | a program ends after 2 s without a pause | the first picture is far below that on our workstation. A long script is not |
| Pixels | `canvas` gives a program the whole screen, one at a time | enough for the first picture. Windows need a program that combines pictures |
| SQLite | `db/1` on `block/1` | nothing. See section 8 |

A proposal for the memory calls, small enough for one table of ranges in each program:

```c
range(bytes, align)        /* an address. Nothing is accessible, nothing is promised */
access(at, bytes, how)     /* none, read, or read and write. Promised from here on */
forget(at, bytes)          /* the pages go back. They stay accessible and read as zero */
release(at, bytes)         /* the addresses are free again; also for a part of a range */
```

`proc_touch` then asks the table whether the address is accessible, instead of comparing it with the end of the heap. Every page that loses
access needs `INVLPG`, on each processor that runs a thread of this program.

Glimmung's roadmap leaves out Linux's system calls, ordinary programs and a desktop. Variant B keeps the first two out of the
kernel. The rest is for the project's owner to decide, and the work needs a ticket there before its code.

## 7. The order of work

Each step has a result that can be checked. Do not begin the next one before.

| | Step | It works when |
|---|---|---|
| 1 | FS, `range`, `access`, `forget`, `release`, each with a small test program of its own in C | reserved pages fault, forgotten pages are zero, and the kernel's count of pages is the same before and after |
| 2 | `v8-static` in the simulator, through the translating library | it prints `30000,60000,90000`, and an endless recursion ends in a JavaScript error |
| 3 | V8 as a service: its loop becomes `wait`, a call to `receive`, then `PerformMicrotaskCheckpoint` | an existing service script gives the same answers with QuickJS and with V8. Compare memory and time |
| 4 | Threads, and waiting on an address | a test with two threads that wake each other a million times, on one processor and on several |
| 5 | `blink-static`, with the fonts and tables inside the file | the picture has the checksum of section 1 |
| 6 | The same picture on the canvas, then keys and pointer | a button in the page reacts; `blink_pump` runs at the time of the next timer |
| 7 | Window and worker together, then several windows | one of our applications runs with unchanged JavaScript |

Step 3 alone gains little: QuickJS needs less than 1 MiB for a service, V8 about 12. It is there because it tests the memory calls
and the C++ runtime with one thread and a fifth of the code.

## 8. From one picture to the desktop

Read the **Linux version** of our desktop, not the one for Genode. There every program has one socket and one shared picture, so the
border to the system is short. The paths are below `/home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/`. The checkout
`source/` beside it lacks the Linux version.

| File | Contents |
|---|---|
| `services/linux/worker.cc` | a worker: V8, one socket, the function `host(op, token, text)` |
| `services/linux/frame.h` | the messages between worker and manager |
| `services/linux/records.cc`, `services/include/database.h` | SQLite as a service: statements, transactions, limits |
| `services/linux/filter.h` | the system calls that remain after the start, for each kind of program |
| `blink/linux/app.cc`, `wire.h` | a window: the picture, input, the loop around Blink |
| `blink/linux/desktop.h`, `desk.h`, `scene.h` | combining the pictures of several windows |
| `blink/linux/README.md`, `host/README.md` | how these programs work together, and how to run them |
| `workspace/studio/apps/`, `desktop_shell/ui/` | the applications, and the window managers Atlas and Tiles |
| `blink/patches/`, `blink/linux-patches/` | all changes to Chromium for the Linux build |

To see the target, run `node native.mjs --desktop --demo` in `host/`.

**SQLite.** The applications never see it. They call the SDK, the manager passes the request to `records`, and the answer is JSON.
On Glimmung this is the place to translate: from a message for `records` to a question for `db/1`. Keep two properties of ours: each application sees only its
own database, and a transaction that is not finished when its owner ends is rolled back.

## 9. Traps that cost us time

| What happens | Why | What to do |
|---|---|---|
| Static Blink ends with `close symbol missing` | Chromium replaces `close` and asks `dlsym` for the real one | `scripts/09-static-dlsym.c` |
| `%` in JavaScript returns `NaN` after text was drawn | GCC 13 forgot `emms` after MMX code in Skia, and the old floating-point registers stay blocked | our build compiles Skia without MMX (`blink/linux-patches/skia`). See GENODE-068 |
| A crash in `V8::Initialize`, or a message about a build configuration | the embedder was compiled with other flags than V8 | take the flags from `scripts/link.sh`, and never mix headers and library of our two V8 builds: Blink's, and the standalone one of `native_html/build-v8.py` |
| `error opening thin archive member` | `libdocument.a` only refers to object files | link where they are, as `scripts/03-build.sh` does |
| Memory grows although V8 frees it | giving back a part of a range is missing or does nothing | test `release` for the beginning, the middle and the end of a range |
| Very large requests fail at the start of Blink | reservations count as memory | section 4 |

**The engine is Chromium 122, without the security fixes that came later.** Show your own documents with it, not pages from the Internet.

## 10. Building on `uu.local`

`uu.local` has 32 processors, 62 GB of memory and 776 GB of free disk. Use it for every build of the engine. `ssh uu.local` works in the local network,
`ssh uu` over Tailscale. The directory `~/genode-066` there is complete: compiler, sources and the objects of all
18,835 steps. The build runs in a container that contains the compiler of this machine, so nothing has to be installed.

```bash
# the first call makes a copy of your own (30 s), later ones compile what has changed
bash scripts/07-build-on-host.sh uu.local f12-blink /home/manuel/code/others/sculpt-lab/g66
```

| Work | Time |
|---|---|
| The first full build, 18,835 steps | 12 min 10 s, on 23 December. A few files failed and were built in later rounds |
| A copy with nothing to do | 28 s, then 6 s for each further call |
| `document.cc` changed | 2 steps, 33 s |
| Linking the test programs | 15 s |

- Leave `~/genode-066` as it is. Copy it, and choose a name of your own.
- The script sends only `blink/renderer`. A change to Chromium itself is a patch in `blink/patches`. Then run `blink/configure.py` and
  send the tree again with `04-send.sh` of GENODE-066.
- Other compiler flags, or another C library, compile everything again.
- Look at `uptime` first, because others use the machine too. Remove your copy when the work is done.
- `distcc` is only for the Genode build, where the sources stay here. GENODE-016 describes it. The Blink build with it took 81 minutes.

## 11. What is known, and what is not

- **Measured here:** sizes, system calls, memory requests, stacks, checksums, and the times on this workstation and on `uu.local`. The results are in
  `sources/results/`.
- **Read in the source:** the comparison with Glimmung, and the origin of the 64 GiB.
- **Proposed and not built:** variant B, the four memory calls, the order of work. Nothing of this has run on Glimmung.
- **Not known:** the speed on the Framework Laptop 12, how much stack and memory a real application needs there, and whether Blink works
  without threads. A complete build from an empty directory has not been proved either (GENODE-016 is open), so
  `~/genode-066` on `uu.local` is worth keeping.

## 12. What to read, in this order

Vault, `/home/manuel/code/wesen/go-go-golems/go-go-parc/`:

1. `Projects/2026/12/12/PROJECT REPORT - V8 Without POSIX - The Substrate Contract for a Bare-Metal Port - A Technical Deep Dive.md`: what V8 expects of a system, layer by
   layer. It describes a newer V8 than ours, so function names can differ.
2. `Research/2026/12/24/PROJECT REPORT - GENODE - Moving a browser desktop from Genode to Linux - A Technical Deep Dive.md`: the desktop as separate programs.
3. `Research/2026/12/17/ARTICLE - Building standalone V8 for Genode without compiling Qt.md`: the build, and the first allocator errors.
4. `Research/2026/12/18/ARTICLE - GENODE-022 - A private SQLite database for Genode components.md`.
5. `Research/2026/12/20/ARTICLE - GENODE-063 - Building a low-memory Blink desktop on Genode.md`: where the memory of a window goes. Read it before you optimize.
6. `Research/2026/12/24/PROJECT REPORT - GENODE-068 - Why drawing text made a remainder wrong - A Technical Deep Dive.md`: the `NaN`, from symptom to cause.

This repository:

- [GENODE-062](../../../20/GENODE-062--removing-libc-from-blink-on-genode/design-doc/01-how-to-run-blink-on-genode-primitives-without-libc.md), every dependency of Blink on a C library
- [GENODE-067](../../../23/GENODE-067--one-v8-process-per-fleet-worker-on-linux/design-doc/01-how-fleet-workers-run-as-separate-v8-processes-on-linux.md) and
  [GENODE-068](../../../23/GENODE-068--atlas-and-tiles-as-a-linux-desktop/design-doc/01-how-atlas-and-tiles-run-as-a-linux-desktop.md), workers and windows on Linux
- [GENODE-016](../../../18/GENODE-016--reproducible-genode-and-chromium-builds/reference/02-building-chromium-with-distcc-on-uu-local.md), the Genode build with `distcc`
