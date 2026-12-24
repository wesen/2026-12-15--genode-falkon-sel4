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

**Commit (docs):** b7848ff — "GENODE-065 explain the Fleet desktop on Linux and keep the first experiments as scripts"

### What I did

- Created the ticket, a branch in this repository and the worktree `g65` for the code.
- Wrote scripts 01 to 04 and repeated both experiments with the current GENODE-063 image.
- Wrote the guide, then checked its statements against the source and revised it.
- Uploaded it with `remarquee upload bundle … --name "GENODE-065 Fleet desktop as Linux processes" --remote-dir "/ai/2026/12/23/GENODE-065" --toc-depth 2 --non-interactive`. The result was `OK: uploaded GENODE-065 Fleet desktop as Linux processes.pdf -> /ai/2026/12/23/GENODE-065`.

### Why

The guide decides the order of the work. Memory comes first, because the desktop cannot start without it.

### What worked

- Both experiments gave the same results from the scripts, also with the newer image.
- With one Blink window, core has 1,155 open files and the window has 218.

### What didn't work

- `Error: target 'test/rpc_time' does not exist`: Genode's build does not follow a symbolic link to a source directory. The script copies it.
- The first Blink run from the script produced an empty log. SDL turns the termination signal into an event, so `fb_sdl` survived core and kept the pipe open. The script now kills the process group.
- `docmgr` needed 10 to 20 seconds of CPU time for each command, so a chain of nine commands ran past two minutes. It finished in the background without errors. `docmgr doctor` still reports the topics `blink`, `linux` and `v8` as unknown.

### What I learned

- `Region_registry` ends at 4,096 attachments, which are 16 MiB of our pool.
- A write to the address of a prepared managed dataspace goes to the wrong place if the attachment has an offset. This is a mistake in the original code, found by reading. Phase 1 tests it.
- The limit of 8,192 open files is a hard limit on this host.
- The loader inside each component installs the system-call filter, not core. My first draft of the guide had this wrong.
- Only our tests use the shared zero pages of `sparse_memory.h`. The finished desktop uses page faults for the codec tables only. The first draft had this wrong too.
- Genode and Linux both use the word *signal*, for different things. The guide now separates them.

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

## Step 3: Managed memory without the limits of the Linux layer

This step covers phases 1 and 2 of the plan. A component on Linux can now attach any number of pages to a managed dataspace, needs one call to core for each of them, and receives page faults. Memory comes from `memfd_create` instead of files in `/tmp`.

A new test program checks this. It fails on the original layer and passes on the new one. I then put four mistakes into a copy of the code to see whether the test notices them.

### Prompt Context

**User prompt (verbatim):** see Step 2. Two reminders arrived during the work: "commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)" and "backfill the diary if appropriate".

**Assistant interpretation:** Implement the memory part of the plan with tests, commit it, and record the work here, including what had not been written down yet.

**Inferred user intent:** A foundation that can carry real Blink windows, and a record that shows how it came about.

**Commit (code):** f98191d — "Support large and demand-populated managed dataspaces on Linux"

### What I did

- `region_registry.h`: replaced the array of 4,096 entries by an AVL tree. The nodes come from anonymous mappings of 64 KiB.
- `linux_dataspace.h`: added `map_info()`, which returns descriptor, size and write permission in one call.
- `region_map_mmap.cc`: added `resolve_fault()`, `fault()`, `fault_handler()` and the list of waiting threads.
- `thread_env.cc`: a function for `SIGSEGV` that receives address and access type and calls `resolve_fault()`.
- `runtime.cc`: `Local_parent::upgrade()`, now part of the source and no longer only a patch in this ticket.
- `ram_dataspace_support.cc`: `memfd_create`, with the old file as fallback. A failed `ftruncate` is now an error.
- `platform.h`: raised the total number of capabilities from 20,000 to 100,000.
- Wrote `src/test/managed_ds`, `run/managed_ds.run`, and the scripts 05 and 06 of this ticket.

### Why

The desktop's Blink allocator attaches every 4 KiB page separately. That made the limit, the four calls and the missing faults one problem. Fixing them below the programs keeps the Blink and V8 files identical to those in the guest.

### What worked

| Check | Original | New |
|---|---|---|
| Upgrade a local session | blocks forever | OK |
| Attach a map that already has content at an offset | not reached | OK |
| 20,000 attachments, move half of them, detect a conflict | not reached | OK |
| Faults for reading and writing, and replacing the zero page | not reached | OK |
| Fault while running on a second stack | not reached | OK |
| Eight threads on the same 500 pages | not reached | OK |
| Three kinds of invalid access | end the program | end the program |

Attaching a page took 109,000 to 129,000 clock ticks in the new version and 405,000 to 545,000 in the original. I measured both alternately with 4,000 pages while the host was busy. On a quieter host, the new version needed 60,000 to 67,000 ticks, which is about 24 µs. With 20,000 pages the cost for each page stays the same.

Mistakes put back on purpose:

| Mistake | Result |
|---|---|
| Offset added to the address | stops in the second test case |
| Type of access ignored | `unexpected number of faults: 2 reads, 0 writes` |
| Linux signal handled on the primary stack | hangs in the case with the second stack, after `encountered dead signal context` |
| No second look at the map under the lock | `region conflicts with existing region` in the case with eight threads |

### What didn't work

- The first full run ended with `lx_socketpair failed with -24`. Every dataspace takes three descriptors in core, and the test had created thousands of single pages. It now frees them and uses 500 pages per map.
- `environment ROM session denied (label="invalid_null")`: in this version of the configuration format, `binary` is a line of its own and not an attribute of `start`.
- Several builds stopped at Genode's strict warnings, for example a cast between function types and pointer members without a copy constructor.
- The fourth mistake did not compile at first, because it left a function unused. I rewrote it as `false && …`.

### What I learned

- About 2,700 dataspaces are possible in the whole system with a limit of 8,192 files. This is now the tightest limit, and the desktop has to be measured against it.
- `memfd_create` also removes the shared file names, so several desktops of one user can run at the same time.

### What was tricky to build

The order in `resolve_fault()` matters. It looks at the map and joins the list of waiting threads under one lock. `attach()` maps the page and wakes the threads under the same lock. If the two steps were separate, a thread could start waiting right after the page had arrived.

The waiting object is on the stack of the waiting thread. It can disappear as soon as its variable changes, so the waking thread keeps only the address of that variable for its last system call.

### What warrants a second pair of eyes

- `segmentation_fault_handler()` runs on the stack in use. A stack overflow therefore ends the program without Genode's message.
- `resolve_fault()` takes the lock of the region maps. A thread that already holds it must never touch a managed dataspace. The code under this lock uses only stack and registry memory.
- On processors other than x86-64, every fault counts as a write. Nobody has tested this.

### What should be done in the future

- Reduce the number of descriptors for each dataspace, if the desktop comes close to the limit.
- Offer the changes to upstream Genode. This needs a decision by the user.

### Code review instructions

Start with `Region_map_mmap::resolve_fault()` and `_wake_faulters()`, then read `attach()`. To run the test and the mistakes:

```bash
cd /home/manuel/code/others/sculpt-lab/g65
export PREPARED=/home/manuel/code/others/sculpt-lab/source
$TICKET/scripts/01-build.sh $TICKET/sources/local/build core lib/ld init test/managed_ds
$TICKET/scripts/05-memory-test.sh $TICKET/sources/local/build
$TICKET/scripts/06-memory-mutations.sh $TICKET/sources/local/mutations
```

### Technical details

Logs are in `sources/memory/`. Everything in this step came from source. The processor is an i7-1165G7, and its clock counter runs at 2.8 GHz.

## Step 4: A socket instead of the serial port

In the guest, new applications arrive over a second serial port, which QEMU offers as a Unix socket. The manager opens this connection when it starts, so the desktop needs a counterpart from the beginning. I moved this part of phase 4 forward and wrote a small server, `lx_terminal`.

### Prompt Context

**User prompt (verbatim):** see Step 2.

**Assistant interpretation:** Provide what the unchanged manager expects from its environment.

**Inferred user intent:** The existing tool for installing applications keeps working.

**Commit (code):** 0ce5edd — "Start the Fleet desktop as Linux processes"

### What I did

- Wrote `repos/os/src/server/lx_terminal` as a hybrid component with a terminal session and a listening Unix socket.
- Built it together with the other Linux drivers: screen, clock, file system, timer.

### Why

Genode has a terminal for TCP, but that needs its own network stack. A Unix socket works with `studio/deploy.py` as it is, and file permissions restrict it to one user.

### What worked

It compiles. It has not been used yet.

### What didn't work

`Single_client is private within this context`: inside a class derived from `Root_component`, the short name refers to the base class. The code now writes `Genode::Single_client`.

### What I learned

The manager needs no change. It reads until there is no more input and accepts a finished connection at any time.

### What was tricky to build

The server has one thread that waits for the socket and an entry point that answers calls. All reads, writes and state changes happen in the entry point. The thread reports activity and then pauses until it is resumed, so no lock is needed.

### What warrants a second pair of eyes

If the host closes a connection within a line, the server adds a newline. The manager then rejects the incomplete command. Its answer could reach the next connection, as it could with the serial port.

### What should be done in the future

Test installing, updating and removing an application.

### Code review instructions

Read `Host_socket::_handle_activity()`, `read()` and `_resume()` in this order.

### Technical details

The server sets the file mask to `0077` while it creates the socket. The socket gets the permissions `0700`, so only its owner can connect.

## Step 5: The desktop starts

`tool/fleet-linux start` now opens the complete Fleet desktop. The shell, the window manager, the database, the manager and the applications run as separate Linux processes. Their program files are the ones from the disk image of GENODE-063.

The first start showed a black screen, because all four programs that use Linux libraries crashed. Two files that Sculpt generates at run time were missing as well.

### Prompt Context

**User prompt (verbatim):** see Step 2.

**Assistant interpretation:** Phase 3 of the plan.

**Inferred user intent:** One command that opens the desktop on the development machine.

**Commit (code):** 0ce5edd — "Start the Fleet desktop as Linux processes"

### What I did

- `repos/gems/experiments/linux/fleet.config`: components and routes, taken from the deployment in Sculpt.
- `tool/fleet-linux`: creates a directory of links to all programs, writes the configuration, starts core, and ends its process group.
- `repos/gems/experiments/linux/README.md`: how to use it and how it differs from the guest.
- Scripts 07 and 08 of this ticket: start on an invisible screen, take a screenshot, press keys.

### Why

Core finds files by name in one directory. Several packages contain files of the same name with different content, for example `index.html` and `service.js`. The script gives such files a prefix and adds a route. All packages stay unchanged.

### What worked

The shell draws its first frame about 1.5 s after the start (1,461, 1,478 and 1,598 ms). The Super key and the launcher work.

![The launcher](../sources/screenshots/03-launcher.png)

### What didn't work

- `Kernel: Segmentation fault (signum=11)`, four times, and a black screen. I suspected my new fault handler. The original layer failed in the same place with `Bad memory access (signum=7)`. The trace showed that `rtc` was started with `ld.lib.so`, although it needs the loader of Linux. Init has the attribute `ld: no` for this. The configuration of the first probe already used it.
- `stop because parent denied ROM-session: label="xray"`, then the same for `components`. Sculpt generates these files at run time. The script now writes fixed ones.
- The launcher answered "Nothing matches" for `notes`. This was correct: a new data directory contains no applications.

### What I learned

A hybrid program that is started without `ld: no` does not produce a clear message. It loads and then crashes inside `ld.lib.so`.

### What was tricky to build

The order in which routes are listed decides which one applies. `label_last` compares only the last part of a label, so `clipboard` also matches a session that an application inside `fleet` opens.

### What warrants a second pair of eyes

`fleet.config` repeats decisions of Sculpt's deployment files. If these change, the copy has to follow. Nothing checks this.

### What should be done in the future

Start it on a real screen. So far, every run used Xvfb. The host's window manager may keep the Super key for itself.

### Code review instructions

Read `assemble()` in `tool/fleet-linux` and compare `fleet.config` with `repos/gems/sculpt/deploy/fleet`.

### Technical details

From source: core, loader, init, timer, `nitpicker`, `event_filter`, `report_rom`, `clipboard`, `pointer`, `black_hole` and the Linux drivers. From packages: `blink_window`, `js_service`, `records`, `wm` and all libraries.

## Step 6: Applications, a restart, and the limit of open files

Applications can be installed, started, updated and removed through the socket. A task that I added by keyboard was still there after a restart of the whole desktop.

With 8,192 open files, there is room for five applications. The sixth one stops the desktop. This limit is set on this host and is not a property of Genode or Linux.

### Prompt Context

**User prompt (verbatim):** "commit and  write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill). Commit and push the bsidian vault when done (go-go-parc vault)."

**Assistant interpretation:** Commit everything, complete this diary, confirm the open points, then write the report.

**Inferred user intent:** A lasting explanation of the result that is correct in its details.

**Commit (code):** ef1a0b9 — "Raise the descriptor limit when starting Fleet on Linux and document it", 8933435 — "fb_sdl: exit when the user closes the window"

### What I did

- Scripts 09 to 14: install applications, count descriptors, test the life cycle, find the limit, measure the start, and test the ways to stop.
- `tool/fleet-linux` raises the soft limit to the hard limit and prints a note if that is low.
- `fb_sdl` now exits when its window is closed.

### Why

The README promised that closing the window ends the desktop. The driver had no code for that, so the promise was wrong until now.

### What worked

- Install, start, read, stop, update to a new version and uninstall: 12 checks, all OK.
- From `install` to a drawn window it takes 0.7 to 0.8 s.
- Closing the window, Ctrl-C and a termination signal end all 21 processes.

| Running | Open files in core |
|---|---|
| Desktop without applications | 3,243 |
| and Tasks | 4,318 |
| and Indexer, which has no window | 4,647 |
| and Notebook | 5,719 |
| and Files | 6,787 |
| and Monitor | 7,882 |
| and Console | 8,191, then `lx_socketpair failed with -24` |

![Five applications](../sources/screenshots/05-five-applications.png)

### What didn't work

- `studio: timed out` for the sixth application. After the message above, core calls `sleep_forever()`. The thread that allocates memory for everyone never answers again.
- `studio/studio` cannot connect to a socket with a long path. Linux allows 107 characters. The scripts change to the directory first.
- My first test of Ctrl-C reported "still running". A shell makes background programs ignore that signal, so the test was wrong and the tool was right. The next version of the test read the log of the previous run and pressed Ctrl-C too early.

### What I learned

- `/etc/security/limits.conf` on this host contains `* soft nofile 4096` and `* hard nofile 8192`. The first process of the system has a limit of 1,048,576. An earlier version of the README called the low value common, which was a guess.
- About 1,398 of 5,722 descriptors were files with three applications. Each has a pair of sockets, so dataspaces account for about three quarters of all descriptors.
- 454 of the memory files had a size of 4 KiB.

### What was tricky to build

Nothing in this step.

### What warrants a second pair of eyes

Every program that uses `fb_sdl` now loses its screen component when the window is closed. Before, nothing happened.

### What should be done in the future

- Reduce the descriptors for each dataspace, or raise the limit on this host. The second needs the administrator.
- Report an error when core runs out of descriptors, and do not block forever.
- Compare memory and the time of a call with the guest.

### Code review instructions

```bash
cd /home/manuel/code/others/sculpt-lab/g65
$TICKET/scripts/11-lifecycle.sh
python3 -B $TICKET/scripts/14-stop.py
$TICKET/scripts/07-desktop.sh limit 9 $TICKET/scripts/12-limit.sh tasks indexer notebook files monitor console
```

### Technical details

Results are in `sources/desktop/`.

## Step 7: Which of the changes does the desktop need?

While writing the report, I ran the desktop on the original layer with only `Local_parent::upgrade` added. It worked. It also passed a heavier test with 100 tasks and 100 changes, and the final picture was identical. The limit of 4,096 attachments and the missing page faults had been found by reading, and no test of the desktop had ever reached them.

### Prompt Context

**User prompt (verbatim):** see Step 6.

**Assistant interpretation:** The report has to say what each change contributes, so this has to be measured.

**Inferred user intent:** A technical analysis that can be trusted.

**Commit (docs):** together with this entry.

### What I did

- Script 15 builds the original layer with the first fix and starts the desktop on it.
- Script 16 fills Tasks and changes the last row. Script 17 counts attached pages by address range.
- Script 13 can now measure another build.
- Corrected sections 5 and 6.2 of the guide.

### Why

Without a control, the report would have called the whole memory layer necessary.

### What worked

| | Only the first fix | All changes |
|---|---|---|
| First frame of the shell | 2,516, 2,519, 2,509, 2,512 ms | 1,471, 1,464, 1,529, 1,532 ms |
| Pages of Blink's allocator at the end | 1,153 | 983 |

### What didn't work

- The first control mixed new drivers with the old core. Hybrid programs contain the library, so they called `map_info`, and core answered with `invalid opcode 4`. The control needs a complete build.
- Notebook did not start in the control: `missing indexer.index`. I had left out an application that it depends on.
- The first count gave 6,003 pages for Tasks. It included V8, which also uses dataspaces of 128 KiB but attaches each as a whole.

### What I learned

The statement "A React application is not [below the limit]" in the guide was an assumption. The uploaded PDF still contains it.

### What was tricky to build

The two users of the same dataspace size can only be told apart by access rights and address. V8's ranges are executable and have exactly 32 pages in each mapping.

### What warrants a second pair of eyes

Whether the additional code for page faults should stay, since the desktop does not use it yet. I think so: without it, the first read of a codec table ends the window.

### What should be done in the future

Open a page with a large picture or a video, and find out whether the codec tables are read.

### Code review instructions

```bash
$TICKET/scripts/15-control.sh tasks indexer notebook
$TICKET/scripts/07-desktop.sh fill 5 $TICKET/scripts/16-fill.sh 100 100
```

### Technical details

Results are in `sources/desktop/fill-*.txt` and `start-time-comparison.txt`.

The report is in the vault go-go-parc as `Research/2026/12/23/PROJECT REPORT - GENODE-065 - Running a Genode desktop as Linux processes - A Technical Deep Dive.md`, commit 93e205a, pushed.

**Clean-up:** I removed the trial builds, the run and state directories of all tests, and the first experiments from the scratch directory, together about 2 GB. `sources/local/build` (Linux layer and drivers) and `sources/local/desktop/depot` (packages from the image of GENODE-063) remain, because the desktop starts from them. The shell still drew its first frame after the clean-up. Scripts 06 and 15 rebuild what they need.

## Step 8: Who needs the open files of core?

Step 6 left open who allocates the many small memory files. Most of them belong to core itself. Core stores the data of each session in a dataspace of its own, and on Linux every dataspace costs three descriptors.

### Prompt Context

**User prompt (verbatim):** "why does it need so many?"

**Assistant interpretation:** Name the causes, with numbers.

**Inferred user intent:** Judge whether the limit is a property of the approach or can be moved.

**Commit (docs):** together with this entry.

### What I did

Script 18 compares the inode numbers of core's memory files with the address space of every process. It ran before and after the start of Tasks.

### Why

The repair depends on the cause. A memory file that never leaves core needs no socket and no descriptor that can be passed on.

### What worked

Starting Tasks adds 243 memory files, 42 opened program and ROM files and 392 objects, which makes 1,073 descriptors:

| Cause | Descriptors |
|---|---|
| 107 pieces of memory of the window | 321 |
| 40 pieces of memory of the worker | 120 |
| 54 pieces that only core uses, nearly all 4 KiB | 162 |
| 42 opened program and ROM files | 126 |
| 42 shared buffers and pieces in other components | 126 |
| 107 other objects such as sessions, threads and signals, and 4 more sockets | 218 |

### What didn't work

- `tail -0` ended the installation script early, so the first "with Tasks" list was a copy of the first one.
- `FileNotFoundError` in `/proc/PID/fdinfo`: core opens and closes descriptors while the script reads them.

### What I learned

`src/core/main.cc` gives a `Sliced_heap` to all services of core. This allocator requests one dataspace for each object. One opened file therefore costs about eight descriptors: two for the session, three for the page with its data, and three for the file.

### What was tricky to build

Nothing in this step.

### What warrants a second pair of eyes

That the 4 KiB pieces are session data follows from the code and from the numbers. I did not trace single allocations.

### What should be done in the future

Give core memory for its own data without a socket and a shareable file. This would save about 600 descriptors for the empty desktop and 160 for each application with a window.

### Code review instructions

Run `scripts/07-desktop.sh owners 6 scripts/18-owners.py` from the checkout, with absolute paths.

### Technical details

The complete list is in `sources/desktop/owners.txt`.
