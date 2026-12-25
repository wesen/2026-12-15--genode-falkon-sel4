---
Title: Diary
Ticket: GENODE-071
Status: active
Topics:
    - genode
    - v8
    - blink
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "How the porting guide and its test programs came about."
LastUpdated: 2026-12-25T10:32:30.510505355-05:00
WhatFor: ""
WhenToUse: ""
---

# Diary

## Step 1: Measure before writing

The guide is for another agent, which builds the microkernel Glimmung. An answer in the chat had already named the main difficulties from
reading alone. Before they went into a document, two small programs were built to check them. Several of the assumptions were wrong.

### Prompt context

**User prompt (verbatim):** "if a friend wanted to hack on their own v8 based operating system, what resources on what we built (directories, files, source, knowledge) should I point them to? do we have a nice README.md to get people started? I want them to basically run the v8 + blink + sqlite setup we have on their microkernel system"

**User prompt (verbatim):** "it's fine they have access, it's my other coding agent" and "they are working in /home/manuel/code/wesen/2026-12-24--f12-os"

**User prompt (verbatim):** "also tell me what the main issues are going to be"

**User prompt (verbatim):** "both" (a porting guide in this repository, and a new beginning for its README), "and give me the paths to them and i'll hand t over", "point to uu.local for builds as well"

### What I did

- Wrote `01-v8-minimal.cc` and `02-blink-minimal.cc`, linked them on `uu.local` against the objects of the Linux build of GENODE-066, and traced them.
- Linked both a second time as static files at a fixed address and checked them against the rules of Glimmung's loader.
- Wrote `07-build-on-host.sh`, so that somebody else can build in a copy and the original objects stay as they are.
- Wrote the guide, and replaced the outdated beginning of the repository's README.

**Engine:** Chromium 122.0.6261.171 with V8 12.2.281.28, compiled from source for Linux in GENODE-066. Nothing came from a binary package.

### What the measurement corrected

| Assumption | Result |
|---|---|
| Blink could exceed Glimmung's limit of 2 s at its start | the first picture is there after 0.07 to 0.1 s of processor time on this workstation |
| The port has to begin with a C library | both programs work as one static file. Only the system calls must be answered: 21 for V8, 50 for Blink |
| Every window costs another 121 MB of program code | the kernel maps read-only pages of a file directly. Only separate uploads have separate copies |
| V8 needs large reservations | without a JIT the largest has 3.2 MiB. The 64 GiB belong to Blink's allocator |

### What did not work

- Linking on this machine: `error opening thin archive member`. The object files are only on `uu.local`.
- The first version of `05-memory-calls.py` lost calls. With several threads `strace` writes one call as two lines, `<unfinished ...>` and `resumed`. In one run
  the 64 GiB appeared, in the next they did not. Six further runs showed them each time, and so the error was in the script.
- The first measurement read the fonts of this machine, because Blink's fontconfig ignores `FONTCONFIG_FILE`. The programs now run in a container with only our two fonts.
- `/usr/bin/time` outside the container measured the container: 2 MiB. It now runs inside.
- Static Blink ended with `close symbol missing`, see `09-static-dlsym.c`.
- `sources/local` was not ignored in the new ticket. `git check-ignore` showed it before the first commit.

### How to check it

Run the commands of section 1 of the guide. They were followed literally in an empty directory after the guide was written, and the checksum was the
same. V8 made the same memory calls except for `brk` (37 instead of 39). Blink made 34 small reservations instead of 30, because its threads do not run in the same order each time.

### Clean-up

- Removed: the copies `~/genode-071` and `~/genode-071b` on `uu.local`, the first round of results, and the programs that need a dynamic loader.
- Kept: `sources/local/run` with `v8-static`, `blink-static` and their traces (about 140 MB, not in Git), because the port begins with them. Remove it when they run on
  Glimmung. Kept on `uu.local`: `~/genode-066`, the objects of the engine.

### Open

- Nothing has run on Glimmung.
- Variant B, a kernel that hands unknown calls back to the program, is a proposal.
