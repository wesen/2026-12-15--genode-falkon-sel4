---
Title: Implementation diary
Ticket: GENODE-067
Status: active
Topics:
    - linux
    - v8
    - sandbox
    - genode
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/host/processes.mjs
      Note: Starts and checks the programs
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/host/groups.mjs
      Note: Control groups
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/host/fleet.mjs
      Note: Rules between applications
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/host/test-attacks.mjs
      Note: Hostile workers
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/services/linux/worker.cc
      Note: V8 worker
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/services/linux/filter.h
      Note: System call filter
ExternalSources: []
Summary: "Fleet manager, workers and database as sandboxed V8 processes on Linux, step by step, with failures and measurements."
LastUpdated: 2026-12-23T23:32:24.616099096-05:00
WhatFor: ""
WhenToUse: ""
---

# Diary

Code: local branch `genode-066-native` in `/home/manuel/code/others/sculpt-lab/g66`. Paths are relative to `repos/gems/experiments`.

## Step 1: Trials, two tickets and two guides

The user accepted the proposal to give every worker a V8 process and to run Atlas and Tiles on Linux. Before writing the guides, I tried each mechanism that the design depends on, so that the guides describe things that work on this machine.

### Prompt Context

**User prompt (verbatim):** "Ok, create two docmgr tickets, and for each, Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable.
Then ipmement them, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)
and yes, use alt"

**Assistant interpretation:** GENODE-067 for the workers, GENODE-068 for the desktop. Each gets a guide in the ticket and on the reMarkable, then the implementation. "use alt" answers my question which key replaces Super.

**Inferred user intent:** The JavaScript applications of the guest run on Linux with isolation that is comparable to the guest, and later with their own window managers.

### What I did

- `scripts/01-delegated-scope.mjs`: a control group without administrator rights.
- `scripts/02-guest-database.cc`: `services/include/database.h` compiled for Linux without a change.
- `sources/blink-calls-after-start.txt`: the system calls of Blink after its start, from `strace`.
- Wrote both guides and uploaded them: `OK: uploaded GENODE-067 Fleet workers as separate V8 processes.pdf -> /ai/2026/12/23/GENODE-067` and `OK: uploaded GENODE-068 Atlas and Tiles as a Linux desktop.pdf -> /ai/2026/12/23/GENODE-068`.

### Why

The control groups were the largest uncertainty. Without delegation by systemd, limits would have needed `setrlimit`, which does not work well with the large address ranges that V8 reserves.

### What worked

- systemd delegates a scope in 90 ms. A child with 32 MiB was ended alone.
- A socket that Node creates as descriptor 3 passes through `bwrap`.

### What didn't work

- My script for the system calls stopped at `wait %3`, because the tool shell has no job control. I ended its two processes by their numbers. Scripts now use process numbers.

### What I learned

Closing one of several windows had never worked as I had told the user. With two windows open, Ctrl+Q in Tasks led to `Fleet tasks restart epoch=4`. The launcher reported every ended window as a crash.

### What was tricky to build

N/A

### What warrants a second pair of eyes

Section 3.4 of the guide states what the design defends against. The rest follows from it.

### What should be done in the future

N/A

### Code review instructions

Read the guide, then run the first two scripts.

### Technical details

The upload contains the guides as they were before the implementation. Section 13 of the guide in the ticket lists what turned out differently.

## Step 2: Two holes between applications

Applications share a database service and a table of open requests. Both let one application act on another. I wrote a test for each hole first and saw both attacks succeed, then fixed them.

### Prompt Context

**User prompt:** see Step 1
**Assistant interpretation:** Phase 1 of the guide.
**Inferred user intent:** see Step 1
**Commit (code):** 2ae95dc "Keep the databases and answers of Fleet applications apart on the host"

### What I did

- `host/records.mjs`: `setAuthorizer` denies `SQLITE_ATTACH`.
- `host/fleet.mjs`: a request stores its target, and only the target can answer it.
- `host/test-fleet.mjs` with both attacks.

### Why

A sandbox would not have closed the first hole. The request for SQL is allowed, and the trusted side executes it.

### What worked

Before the change:

```text
actual: 'read: private note',
actual: { balance: '0' },
```

After the change both tests pass, and so do the 37 existing ones.

### What didn't work

- The first version of the second test waited with `api.after` inside `snapshot`. A worker delivers timers through the same queue as requests, so the request waited for itself and the test ended after 50 s. The test now makes 300 short queries instead.

### What I learned

The numbers of requests start at 1 and are easy to guess.

### What was tricky to build

N/A

### What warrants a second pair of eyes

`VACUUM INTO` uses `ATTACH` internally. It is refused too, and `test-attacks.mjs` checks this for the new service.

### What should be done in the future

N/A

### Code review instructions

`node --test test-fleet.mjs` in `host`.

### Technical details

Constant `SQLITE_ATTACH` is 24. Genode's version uses `sqlite3_limit(..., SQLITE_LIMIT_ATTACHED, 0)`.

## Step 3: Programs outside of Node

The manager, the workers and the database became programs of their own. `Fleet` kept all rules and received the way to run a program as a parameter. The same tests therefore check contexts in Node and separate processes.

### Prompt Context

**User prompt:** see Step 1
**Assistant interpretation:** Phase 2 of the guide.
**Inferred user intent:** see Step 1
**Commit (code):** 6a86028 "Run the Fleet manager, workers and database in sandboxed processes"

### What I did

- `services/linux/frame.h`, `worker.cc`, `records.cc`, `Makefile`.
- `host/processes.mjs`: sandboxes, frames, the queue of the database.
- `host/fleet.mjs`: `inside()` is the version for development.
- `scripts/03-link.sh` links on uu, where the object files of V8 are.

### Why

The rules must be on the trusted side. `fleet_worker` checks nothing for security, because a hostile worker has replaced it.

### What worked

37 of 37 tests with contexts and 37 of 37 with processes.

### What didn't work

- `no matching function for call to ... Set(bool)` in `worker.cc`: `ReturnValue::Set(bool)` is not a const member and my variable was const.
- `ReferenceError: waiting is not defined` in the version with contexts, a constant that I had not written.

### What I learned

- `host('state')` may return an older report than the last `graph`. In the guest, `init` also reports later, so the manager already copes with this.
- A request to a stopped worker was never answered. It now gets `{"error":"stopped"}`.

### What was tricky to build

JavaScript calls `host` and expects a result at once. The worker answers `time`, `state`, `source`, `alarm` and the check for open requests itself. The report travels before the question that needs it, and the order on one socket is fixed.

### What warrants a second pair of eyes

`frames()` in `processes.mjs` pauses a socket after 1,000 frames within 50 ms.

### What should be done in the future

N/A

### Code review instructions

Read `frame.h`, then `launch()` in `processes.mjs`, then `#component` in `fleet.mjs`.

### Technical details

V8 and ICU come from the source build of GENODE-066 (Chromium 122.0.6261.171, V8 12.2.281.28, GCC 13 on uu). SQLite is the amalgamation in the same tree. Node 24.18 only runs the launcher.

## Step 4: Limits, filters, and closing a window

Each program now has a control group and a filter for system calls. The launcher distinguishes a closed window from a crashed one, and Monitor shows measured memory.

### Prompt Context

**User prompt:** see Step 1
**Assistant interpretation:** Phases 3 to 5 of the guide.
**Inferred user intent:** see Step 1
**Commit (code):** ecfcda3 "Limit and measure Fleet programs, filter their system calls, tell closing from crashing"

### What I did

- `host/groups.mjs`, `services/linux/filter.h`, changes in `display.cc`, `app.cc` and `native.mjs`.
- `scripts/04-window-test.sh`: four windows under i3 with typing, closing, two crashes and the end.

### Why

`FLEET_STRICT=1` turns a missing entry in the filter into an error with a number. Without it, a missing entry could show up later as a strange fault.

### What worked

39 of 39 tests in strict mode. From the window test:

```text
  indexer.5: 2.7 MiB of 64, 3 processes, filter 002
  manager.2: 4.4 MiB of 128, 3 processes, filter 002
  tasks.3: 2.8 MiB of 64, 3 processes, filter 002
  tasks_ui.4: 20.2 MiB of 704, 3 processes, filter 002
after Ctrl+Q in Tasks: window 0, groups 0
after closing Files with i3: window 0, groups 0
after a crash of Notebook: window 1
after a second crash: window 0
exit 0
```

![Monitor with measured memory](../sources/images/01-monitor-measured.png)

### What didn't work

- `forbidden system call 329` in strict mode and `Check failed: base::MemoryProtectionKey::SetPermissionsAndKey` without it. V8 calls `pkey_mprotect`. It was missing in my list, because the trace of system calls came from Tasks and did not contain it.

### What I learned

- `display` ignored `open ID` while the previous window with the same name was still closing. The new window never appeared, and only the automatic restart hid this. Windows now have numbers that are not used again.
- The kernel charges memory to the group in which it was first used. The figure for the group `host` is therefore too low, since Node starts before the group exists. Programs start inside of their group and are correct.

### What was tricky to build

The launcher ends when no window is left. After a crash there is briefly none, although the manager is about to open one. `native.mjs` therefore asks the manager a question first. Its answer arrives after the new list of programs.

### What warrants a second pair of eyes

The three lists in `filter.h`. `openat` is limited to reading for windows, and `clone` to threads.

### What should be done in the future

A longer use of Notebook and Files in strict mode, with characters that need other fonts.

### Code review instructions

`FLEET_STRICT=1 scripts/04-window-test.sh CHECKOUT DIRECTORY`.

### Technical details

The filter mode 2 in `/proc/PID/status` means that a filter is active. The first two processes of each group belong to `bwrap` and have none.

## Step 5: Attacks and measurements

A hostile application now tries to leave its process, to stop the others and to imitate them. After each attack a second application must still store data.

### Prompt Context

**User prompt:** see Step 1
**Assistant interpretation:** Phase 6 of the guide.
**Inferred user intent:** see Step 1
**Commit (code):** 1f2cdd8 "Attack the Fleet processes in a test"

### What I did

- `host/test-attacks.mjs` with 14 attacks, and `services/linux/hostile.cc`, a program in the place of `fleet_worker`.
- `scripts/05-hostile-window-test.sh` and `06-early-end-test.sh`: the tests of GENODE-066 for the new commands of `display`.
- `scripts/07-requests.mjs` and `08-start-time.sh` compare with `f423fca`.

### Why

The program `hostile.cc` installs the same filter as the real one, because it stands for code that runs after a fault in V8.

### What worked

All 14 attacks fail. The other application answered within 100 ms in every case, usually in 2 ms. All five hostile windows are contained, and 10 of 10 keys arrive beside each.

| Measurement | Before | After |
|---|---|---|
| Four windows and five workers, six runs | median 1939 ms | median 1707 ms |
| Empty question to the manager | 0.03 to 0.04 ms | 0.10 to 0.12 ms |
| Window asks for its state | 0.11 to 0.12 ms | 0.38 to 0.47 ms |
| A task is stored, on ext4 | 6.5 to 6.7 ms | 7.3 to 13.5 ms |

The runs for the start overlap (1777 to 2316 ms and 1603 to 2199 ms), so I only conclude that it did not become slower. Storing depends mostly on the disk.

### What didn't work

- The attack with `LIKE '%a%a%...'` did not work. SQLite gives up early on such patterns. `instr` on two blobs of 8 and 4 MB runs inside one instruction and does work. The launcher then replaces the service after three seconds.
- The first run of the hostile windows showed 0 of 10 keys. `$((number++))` ran in a background shell, so all five attacks shared one screen. I discarded the run.

### What I learned

`PRAGMA hard_heap_limit=1000` from one application lowers the limit of the whole process. The service sets its limit again for each request. With the limit set only once, the test fails, so it detects this.

### What was tricky to build

SQLite's progress function runs between instructions only. A second limit outside of the process is necessary.

### What warrants a second pair of eyes

An application can still slow down others with statements of just under one second. There is no limit for processor time or disk space.

### What should be done in the future

- `cpu.weight` for the groups. The controller is delegated already.
- A total limit for the size of one database.

### Code review instructions

`node --test test-attacks.mjs` in `host`, about 20 seconds.

### Technical details

- Evidence: `sources/hostile-windows.txt`.
- The machine was in use by other programs during the measurements.
