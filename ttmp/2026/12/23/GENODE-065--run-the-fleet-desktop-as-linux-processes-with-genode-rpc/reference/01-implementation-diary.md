---
Title: Implementation diary
Ticket: GENODE-065
Status: active
Topics:
    - genode
    - linux
    - blink
    - v8
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: "Chronological record of the Linux version of the Fleet desktop: experiments, failures, fixes and measurements."
LastUpdated: 2026-12-23T20:04:15.695521986-05:00
WhatFor: ""
WhenToUse: ""
---

# Implementation diary

This diary records how the Fleet desktop came to run on the Linux host. The [guide](../design-doc/01-how-the-fleet-desktop-runs-as-linux-processes.md) explains the system. This file explains what was tried, in order.

## Step 1: Do our programs run on Linux at all?

Before designing anything, I tried the program files from the current desktop image on Genode's Linux layer. Four V8 workers exchanged records and notifications without any change. A Blink window stopped before its first frame, because a request to increase the memory of a local session went to a component that never answers it. With one added function, the window rendered HTML and ran JavaScript.

### Prompt Context

**User prompt (verbatim):** "Ok, so what i want to do is have my sculpt \"v8 / v8 + blink\" processes run on this linux host, and kind of do RPC the way they would on genode base-hw itself. Woudl that be possible, without OS support? how would we potentially handle the memory management, and the communication between the processes?"

**Assistant interpretation:** Find out whether the existing programs can run as Linux processes with Genode's RPC, and what memory and communication would need.

**Inferred user intent:** Develop and debug the desktop on the host without booting a guest.

**Commit (code):** none, this step only used a scratch copy of `repos/base-linux`.

### What I did

- Built `core-linux`, `ld-linux.lib.so`, `init`, `linux_timer` and `fb_sdl` from `f74d0f7`. This took about 65 seconds.
- Copied `js_service`, `blink_window`, their libraries and resource packs out of the image with `debugfs`, which needs no mount and no root access.
- Wrote a small client, `rpc_time`, that measures calls to `report_rom` and the allocation of dataspaces.
- Ran everything in an invisible X server and took a screenshot.

### Why

The program files are independent of the kernel in theory. Running the real files answers whether that is true in practice, and it is much faster than reading all of the code.

### What worked

- Workers: `PASS save replay console isolation edit exact Unicode notification revision=2`.
- Blink with the added function: `blink first frame demo`. The JavaScript on the page printed the right sum.
- A call takes about 15 µs on the idle host, and allocating, mapping and freeing 64 KiB takes about 155 µs. An earlier run on a busy host measured about 41 µs and 400 to 500 µs.

![A page rendered by Blink as a Linux process](../sources/screenshots/01-probe-blink.png)

### What didn't work

- Blink printed nothing after loading. The cause was `rm.upgrade()` in `blink/pool/pool.cc`. `Local_parent` handles `session` and `close` for local sessions, but not `upgrade`.
- One-line routes such as `+ service X | + parent | + any-child` nest the second target into the first, and the session fails with `no route to service`.
- With `any-child` before `parent` in a default route, ROM requests went to `report_rom`, which waits for a report that never comes. There was no error message.
- Taking the program and the `.pak` files from two different images gave `resource pack has no HTML stylesheet`.

### What I learned

- Region maps are local objects on Linux. This is the root of all memory problems found so far.
- The library asks core four times for every attachment.

### What was tricky to build

`strace -f` on the whole system slowed it down so much that it did not finish. Restricting the run to one component and one group of system calls showed the missing answer to `upgrade`.

### What warrants a second pair of eyes

The fix answers every upgrade of a local session with success. The memory for a local region map comes from the component's own heap, so nothing is lost, but the donated amount is also not tracked.

### What should be done in the future

See the plan in section 9 of the guide.

### Code review instructions

Start with `scripts/probe/local-parent-upgrade.patch`. Then run `scripts/03-probe.sh` twice, with the original and with the patched build.

### Technical details

Program files came from the package builds in the image with the SHA-256 `c1a09d00…`. Core, loader, init, timer and screen driver came from source.

## Step 2: Ticket, repeatable scripts and the guide

I moved the experiments from a scratch directory into this ticket and ran them again from there. Then I read the Linux layer, our memory code and the deployment of the desktop, and wrote the guide. Reading turned up four more problems that a small test page does not trigger.

### Prompt Context

**User prompt (verbatim):** "Create a new docmgr ticket, and Create a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable. Copy your experiments in the scripts folder of the ticket (or source depending), so we can keep track of the work you did) Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)"

**Assistant interpretation:** Create the ticket, write and deliver the guide, keep the experiments, then implement the plan with commits and this diary.

**Inferred user intent:** A result that another person can understand, repeat and continue.

**Commit (code):** none yet.

### What I did

- Created the ticket, a branch in this repository and the worktree `g65` for the code.
- Wrote scripts 01 to 04 and repeated both experiments with the current GENODE-063 image.
- Wrote the guide, then checked its statements against the source and revised it.

### Why

The guide decides the order of the work. Memory comes first, because the desktop cannot start without it.

### What worked

- Both experiments gave the same results from the scripts, also with the newer image.
- With one Blink window, core has 1,155 open files and the window has 218.

### What didn't work

- `Error: target 'test/rpc_time' does not exist`: Genode's build does not follow a symbolic link to a source directory. The script copies it.
- The first Blink run from the script produced an empty log. SDL turns the termination signal into an event, so `fb_sdl` survived core and kept the pipe open. The script now kills the process group.

### What I learned

- `Region_registry` ends at 4,096 attachments, which are 16 MiB of our pool.
- A write to the address of a prepared managed dataspace goes to the wrong place if the attachment has an offset. This is a mistake in the original code, found by reading. Phase 1 tests it.
- The limit of 8,192 open files is a hard limit on this host.
- The loader inside each component installs the system-call filter, not core. My first draft of the guide had this wrong.

### What was tricky to build

Two instances of core for the same user share the names of their memory files. The scripts therefore run one after the other until phase 1 removes the files.

### What warrants a second pair of eyes

The rule for the signal stack in section 7.5 of the guide. A mistake there would corrupt memory without a clear symptom.

### What should be done in the future

Phase 1 of the plan.

### Code review instructions

Read sections 5 to 7 of the guide next to `region_map_mmap.cc` and `pool.cc`.

### Technical details

`sources/probe/` has the logs and the process table. The host is `Linux 6.8.0-155`, and `/tmp` is on ext4.
