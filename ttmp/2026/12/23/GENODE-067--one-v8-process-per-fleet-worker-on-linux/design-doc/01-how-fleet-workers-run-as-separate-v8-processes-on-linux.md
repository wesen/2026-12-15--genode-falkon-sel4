---
Title: How Fleet workers run as separate V8 processes on Linux
Ticket: GENODE-067
Status: active
Topics:
    - linux
    - v8
    - sandbox
    - genode
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/services/js/runtime.js
      Note: The runtime shared by manager and workers
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/host/fleet.mjs
      Note: Routing and rules
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/services/include/agent.h
      Note: The same task in the guest
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/services/include/database.h
      Note: Rules for data
    - Path: abs:///home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments/host/native.mjs
      Note: Launcher
ExternalSources: []
Summary: "Explains how the manager, workers and database of Fleet work, and designs separate sandboxed V8 processes with limits for Linux."
LastUpdated: 2026-12-23T23:32:52.796729646-05:00
WhatFor: "Onboarding an engineer who will build, debug or extend the Linux processes of Fleet workers."
WhenToUse: "Before changing host/fleet.mjs, host/processes.mjs or services/linux."
---

# How Fleet workers run as separate V8 processes on Linux

Fleet is a set of small JavaScript applications. Each application has a **worker**, which stores its data and answers questions, and usually a **window**, which draws the interface. On Linux, every window already runs in a sandboxed process of its own. The workers do not. They all run inside one Node process that has every right of the user.

This guide explains how the parts work today and designs the change that gives each worker its own process with its own V8 engine. After reading it you should be able to follow a click from a window to the database and back, say which program enforces which rule, and implement the plan in section 9.

The guide describes code at revision `f423fca` of the branch `genode-066-native`. All paths without a leading slash are relative to `repos/gems/experiments`. Three words mark the kind of a statement:

- **Today** means the code does this now.
- **Measured** means a script or trial in this ticket or in GENODE-066 produced the result.
- **Proposed** means the work in section 9 has to make it true.

## 1. The goal

A person starts the applications with one command:

```text
cd repos/gems/experiments/host
node native.mjs --apps tasks,files
```

This command should keep working in the same way. What changes is the set of processes behind it.

| | Today | Proposed |
|---|---|---|
| Code of a worker runs in | the Node process `native.mjs` | its own process `fleet_worker` |
| JavaScript engine | the V8 inside Node 24 | our own V8 12.2, as in the guest |
| A worker that escapes from JavaScript has | all rights of the user | one socket |
| An endless loop in one worker stops | all applications | that application |
| Memory of an application | has no limit | has the limit from its manifest |
| Memory figures in Monitor | are invented | are measured |

The last row follows from the others. Once each worker and each window is a process in a group of its own, the Linux kernel counts the memory of that group, and Monitor can show it.

## 2. The parts of Fleet

### 2.1 Packages

An application is delivered as a **package**, one JSON object with the source code and a list of permissions. Today `studio/build.mjs` generates it from the TypeScript sources in `workspace/studio/apps/NAME`. These are the important fields:

| Field | Meaning | Example |
|---|---|---|
| `id` | name of the application, also its identity | `tasks` |
| `service` | JavaScript source of the worker | |
| `view`, `css`, `html` | source of the window | |
| `database` | `private` for a database, or `none` | `private` |
| `imports` | methods of other applications it may call | `notebook.openfile` |
| `exports` | methods it offers, with argument types | `summary` |
| `resources.ram` | memory for the worker in MiB | `64` |

### 2.2 Three programs written in JavaScript

- The **manager** (`workspace/studio/fleet/manager.js` and `policy.js`) installs packages, decides which applications run and forwards calls between them. It checks every call against `imports` and `exports`.
- A **worker** (`workspace/studio/fleet/worker.js`) loads the `service` source of one package and executes its methods.
- A **window** runs the `view` source in Blink. This part is already separate and changes little here.

The manager and the workers share a small runtime, `services/js/runtime.js`. It turns incoming events into function calls and offers `call`, `reply` and `log` to the code above it.

### 2.3 One function connects them to the outside

Neither the manager nor a worker can open a file or a socket. Their JavaScript environment contains no such functions. There is exactly one addition to the plain language, a function named `host`:

```js
host(op, token, text)   // returns a value at once, usually true or false
```

`op` names an operation, `token` is a number and `text` is a string of up to 64 KiB. In the other direction, the environment calls one function that the runtime returned when it was loaded:

```js
receive(topic, text)
```

This narrow connection is the reason why the change is possible without touching the applications. Whoever supplies `host` and calls `receive` can run the manager and the workers.

- In the guest, `services/include/agent.h` supplies them with Genode sessions, and each worker is a component `js_service`.
- On Linux, `host/fleet.mjs` supplies them **today** as functions inside Node.
- The **proposed** program `fleet_worker` supplies them with messages on a socket.

### 2.4 The operations

This table lists every operation that `host` accepts. "Answer" tells how the result arrives, either as the return value or later as an event.

| `op` | Used by | Purpose | Answer |
|---|---|---|---|
| `log` | all | write a line to the log | |
| `time` | all | microseconds since the start | return value |
| `alarm` | worker | wake up after `token` microseconds | event `alarm` |
| `call` | manager, worker | a request to the database service | event `response` |
| `control` | worker | a question to the manager | event `control` |
| `inbox` | worker | wait for work from the manager | event `inbox` |
| `changed` | manager, worker | tell the window or the shell to ask again | |
| `reply` | manager, worker | answer the request with number `token` | |
| `http` | worker with network | answer an HTTP request | |
| `exit` | worker | end this program | |
| `graph` | manager | publish which programs should run | |
| `state` | manager | the last report about running programs | return value |
| `source` | manager | who sent the request with number `token` | return value |
| `ack` | manager | answer the operator | |

`call`, `control` and `inbox` allow one open request each. While a request is open, `host` returns `false` for another one of the same kind. The runtime relies on this.

### 2.5 One click, today

A person ticks off a task. The following happens now:

```text
 blink_app (sandbox)          native.mjs (one Node process)
 +--------------+   /service  +---------------------------------------+
 | window Tasks | ----------> | native.mjs   reads one record          |
 |              |  1 request  |   fleet.view('tasks', text)            |
 |              |             |     worker Tasks: receive('17', text)  |
 |              |             |       host('call', 0, SQL)             |
 |              |             |         records.mjs: SQLite            |
 |              |             |       receive('response', rows)        |
 |              | <---------- |       host('reply', 17, new state)     |
 +--------------+   2 answer  +---------------------------------------+
```

Everything on the right happens in one thread. The worker for Tasks, the worker for Notebook, the manager, the database and the code that starts sandboxes take turns there.

## 3. What is wrong with one Node process

### 3.1 `vm` contexts are not a boundary

`host/fleet.mjs` runs each worker with `vm.runInNewContext`. This gives the worker its own global object, so it does not find `require` or `process` there. It does not give the worker its own memory or its own rights. The documentation of Node says that the module is not a security mechanism.

A worker with a package from somebody else could therefore read the files of the user, as long as it finds one way out of its context.

### 3.2 A database is not private

**Measured** in GENODE-066: one application can open the database of another. Every application may send SQL for its own database. SQL has a command that opens a second file:

```sql
ATTACH '/…/app-notebook.db' AS other;
SELECT t FROM other.n;            -- returned "private note"
```

The service in the guest forbids this with one line in `services/include/database.h`:

```cpp
sqlite3_limit(file.db, SQLITE_LIMIT_ATTACHED, 0);
```

The JavaScript copy for the host, `host/records.mjs`, lacks this line. A sandbox for workers would not help here, because the request for SQL is allowed and Node executes it.

### 3.3 Other weaknesses

- **An endless loop stops everything.** `while(true){}` in one worker keeps the only thread busy. The same is true for an endless SQL query.
- **A reply is accepted from anybody.** `fleet.mjs` looks up the number of a request in one table and does not check that the request was sent to the worker that now replies. A worker could answer a question that was meant for another one.
- **A window can send requests without waiting.** The window program refuses a second request, but it runs in the sandbox. The launcher must assume that it does not refuse, and it currently accepts any number.
- **The log is open.** Programs in the sandbox write directly to the terminal of the user. They can send control sequences there.
- **Closing a window reopens it.** **Measured** in this ticket: with two windows open, Ctrl+Q in Tasks closes it, and the manager starts it again. The launcher reports every ended window as a crash, and the manager repairs one crash automatically.

### 3.4 What the threat is

The design should state what it defends against. We assume that the JavaScript of one application is hostile, and that it has found a fault in V8 or Blink that lets it execute any machine code in its process. We want the following to remain true:

1. It cannot read or change the data of another application.
2. It cannot read files of the user or use the network.
3. It cannot stop the other applications from working.

We do not defend against a fault in the Linux kernel, although a filter for system calls makes one harder to reach. We also do not limit how much processor time an application uses.

## 4. The Linux mechanisms

Four mechanisms of the kernel appear in this design. Each answers a different question.

| Mechanism | Question it answers | Used through |
|---|---|---|
| Namespaces | What can the process see? | `bwrap` |
| Control groups | How much can it use? | files in `/sys/fs/cgroup` |
| Seccomp | Which system calls can it make? | `seccomp(2)` |
| Socket pairs | Whom can it talk to? | `socketpair(2)` |

### 4.1 Namespaces and `bwrap`

A namespace gives a group of processes a separate view of one part of the system. `bwrap --unshare-all` creates a new one of every kind. The process then sees no other processes, no network interfaces except an unusable `lo`, and only files that were named on the command line. GENODE-066 uses this for windows already.

### 4.2 Control groups

A **control group**, or cgroup, is a directory below `/sys/fs/cgroup`. A process belongs to exactly one group, and its children start in the same one. The kernel adds up what all processes of a group use and applies limits to the sum. Files in the directory show the figures and set the limits:

| File | Purpose |
|---|---|
| `cgroup.procs` | write a process number to move the process here, `0` for oneself |
| `memory.max` | limit in bytes. Beyond it, the kernel ends processes of this group |
| `memory.swap.max` | limit for memory moved to disk |
| `memory.oom.group` | `1` to end the whole group together |
| `memory.stat` | what the memory is used for |
| `pids.max` | largest number of processes and threads |
| `cgroup.kill` | write `1` to end all processes of the group |

Normally only the administrator may create groups. The service manager systemd can **delegate** a part of the tree to a user. Our launcher asks for this with one call over D-Bus, the message system of the desktop:

```text
org.freedesktop.systemd1.Manager.StartTransientUnit(
    "fleet-PID.scope", "fail",
    [ PIDs = [PID],  Delegate = true ], [])
```

systemd then moves the launcher into a new group that belongs to it. **Measured** with `scripts/01-delegated-scope.mjs`: the call takes 90 ms, needs no password, and a child with a limit of 32 MiB was ended after it had filled 26 MiB of data. The launcher was not affected.

There is one rule to know. A group with limits for its children may not contain processes itself. The launcher therefore moves into a child group named `host` before it switches the limits on.

```text
fleet-4711.scope/            delegated to us, contains no process itself
  host/                      native.mjs and display
  manager/                   memory.max = 128 MiB
  records/                   memory.max = 64 MiB
  tasks/                     memory.max = 64 MiB     from the manifest
  tasks_ui/                  memory.max = 704 MiB    from policy.js
```

### 4.3 Seccomp

Seccomp attaches a small program to a process. The kernel runs it before every system call, and it decides whether the call is executed. The filter cannot be removed, and children inherit it. A process may install one without special rights after it has set the flag `no_new_privs`, which `bwrap` does.

The best moment to install the filter is after the engine has started and before the first line of application code. Starting needs many calls, such as opening files and creating threads. Running needs few. **Measured** while typing and resizing in Tasks: Blink made calls of only 14 kinds after its start, mainly `poll`, `recvmsg`, `madvise`, `futex` and `mprotect`.

### 4.4 Socket pairs

`socketpair` creates two connected ends without a name. Nobody else can connect to them. Node creates such a pair if a child is started with an additional entry `'pipe'` in `stdio`, and the child finds its end as descriptor 3. **Measured** with the same trial: the descriptor survives `bwrap`.

This has an important consequence for identity. The launcher knows which process holds the other end, because it created both. A worker never has to say who it is, and it cannot claim to be somebody else. The guest obtains the same property from the labels of Genode sessions.

## 5. The proposed processes

```text
 native.mjs   trusted. Starts programs, passes messages, runs no application code
   |
   +-- fleet_worker  manager     manager.js in our V8     no files, no network
   +-- fleet_worker  tasks       worker.js + package      no files, no network
   +-- fleet_worker  notebook    worker.js + package      no files, no network
   +-- fleet_records             SQLite, database.h       only the data directory
   |
   +-- display                   trusted. Windows, input, clipboard
         +-- blink_app  tasks    Blink                    no network, fonts only
         +-- blink_app  notebook
```

Every line except `native.mjs` and `display` runs in a sandbox.

### 5.1 Who is allowed to do what

| Program | Files | Talks to | Decides |
|---|---|---|---|
| `native.mjs` | all | all | which process gets which message |
| manager | none | launcher | which applications run, who may call whom |
| worker | none | launcher | nothing about others |
| `fleet_records` | data directory | launcher | what a request may do with files |
| `display` | none needed | X server, windows | which window gets input |
| `blink_app` | fonts, read-only | `display`, launcher | nothing about others |

### 5.2 Decision: the manager gets a process too

The manager could stay in Node, since its source belongs to us. It handles the source of packages, however, and checks their syntax with `new Function(p.service)`. It also processes answers from all workers. A process of its own costs one more start of about 10 ms and gives the same structure as in the guest, where the manager is a component. After this change, Node executes no code from a package at all, not even for a syntax check.

### 5.3 Decision: the database service of the guest

Three places for the database were considered.

| Option | For | Against |
|---|---|---|
| Keep it in Node | no work beyond the missing limit | an endless query stops the launcher, a fault in SQLite has all rights of the user |
| Inside each worker | an endless query stops only its author | the worker needs access to files. Files lists all databases, so it could read them |
| A separate service | the worker has no files, rules are in one place | one more process, a slow query delays other applications |

The third option is how the guest works, and its source can be used. **Measured** with `scripts/02-guest-database.cc`: `database.h` compiles on Linux without a change and stores data. The limit for `ATTACH` and the checks for document names come with it.

The remaining disadvantage needs two additions, because one endless query would block all applications. SQLite can call a function regularly while a statement runs. `fleet_records` uses it to stop a statement after one second. It also limits how much memory SQLite may use and how large a file may grow. All of this can be installed from outside of `database.h` through `sqlite3_auto_extension`, which SQLite calls for every new connection.

### 5.4 Decision: the worker program knows nothing about Fleet

`fleet_worker` could check whether an operation is allowed. This would be useless as a protection, because a hostile worker has replaced the program. All rules must be on the other side of the socket. The program therefore only transports operations and answers the ones that need an immediate result.

## 6. The protocol

### 6.1 Frames

Each message on the socket is a **frame**, a header of 16 bytes followed by text in UTF-8.

```text
 byte 0        4        8                16
 +--------+--------+----------------+------------------
 | size   | token  | op, 8 letters  | size bytes of text
 +--------+--------+----------------+------------------
   uint32   uint32   padded with 0
```

The socket is a stream, so a frame may arrive in pieces, and one read may return several. Both sides collect bytes until a frame is complete. `size` is at most 65,536 plus room for a label. The launcher ends a process that announces a larger one, because nothing after it could be trusted.

An operation as text costs a few bytes more than a number. In return, `strace -e trace=sendto` shows what a worker is doing.

### 6.2 From the worker to the launcher

`log`, `call`, `control`, `inbox`, `changed`, `reply`, `http` and `exit` are sent as they are. The manager may also send `graph` and `ack`. Any other operation ends the process.

### 6.3 From the launcher to the worker

| `op` | `token` | Text | Becomes in JavaScript |
|---|---|---|---|
| `start` | | role | `receive('start', role)` |
| `response` | | JSON | `receive('response', text)` |
| `control`, `inbox` | | JSON | `receive('control', text)` |
| `request` | number | label, line break, JSON | `receive('17', text)` |
| `serve` | | `GET /path` | `receive('GET /path', '')` |
| `state` | | report | stored for `host('state')` |
| `exited` | | report | `receive('child_exit', text)` |
| `operator` | | JSON | `receive('operator', text)` |

### 6.4 Operations that need an answer at once

JavaScript calls `host` like an ordinary function and expects the result immediately. Waiting for the launcher in this moment would be slow, and the worker would need a way to set aside other messages that arrive first. The design avoids it. Each such operation can be answered inside the process:

- `time` reads the clock.
- `alarm` stores a deadline. The main loop uses it as the timeout of `poll`.
- `state` returns the text of the last `state` frame.
- `source` returns the label that arrived with the `request` frame.
- `call`, `control` and `inbox` return `false` while an earlier one is open. The worker keeps one flag for each.

The order of messages on a socket is fixed. If the launcher sends a new `state` before it forwards a question, the manager sees the new state when it answers this question. Monitor uses this to get current figures.

### 6.5 The main loop

```text
start V8, load /service.js, keep its result as receive
install the seccomp filter
send all JavaScript events in the order of their arrival:

loop:
    timeout = alarm is set ? time until alarm : forever
    poll(socket, timeout)
    if alarm is due:        clear it, receive('alarm', '')
    for each complete frame:
        update flags, state or label
        receive(topic, text)
        run microtasks                 // continue promises
    if receive threw an exception:     log it, exit(1)
    if the socket is closed:           exit(0)
```

Microtasks are the continuations of promises. V8 does not run them by itself in this configuration. Without `PerformMicrotaskCheckpoint` after each event, every `await` would wait forever.

### 6.6 The same click, afterwards

```text
 blink_app        native.mjs              fleet_worker tasks     fleet_records
    |  request        |                         |                      |
    |---------------->|  request 17 label+text  |                      |
    |                 |------------------------>|  call, SQL           |
    |                 |<------------------------|                      |
    |                 |  call 5 label+text      |                      |
    |                 |----------------------------------------------->|
    |                 |  response 5             |            SQLite    |
    |                 |<-----------------------------------------------|
    |                 |  response               |                      |
    |                 |------------------------>|                      |
    |                 |  reply 17               |                      |
    |                 |<------------------------|                      |
    |  state          |                         |                      |
    |<----------------|                         |                      |
```

Every arrow between two sandboxes passes the launcher. It adds the label, such as `fleet -> tasks -> call`, and the receiver uses only this label to decide who is asking.

## 7. The launcher

### 7.1 A replaceable way to run programs

`host/fleet.mjs` serves two users. `dev.mjs` shows the desktop in a browser and should keep running everything in one process, because it starts quickly and is easy to debug. `native.mjs` needs processes. The class `Fleet` therefore receives the way to run a program as a parameter:

```js
new Fleet(directory, {
  // Starts a program. handler(op, token, text) receives its operations.
  // The result has event(topic, text, label) and stop().
  run(name, code, limits, handler, ended) { … },
  // Answers a request to the database service.
  records: { run(owner, text), close() },
  // Bytes in use by a child, for the report to the manager.
  usage(name) { … }
})
```

Without these parameters, `Fleet` behaves as before. The rules stay in `Fleet`, so both ways use the same ones, and the existing tests cover them.

### 7.2 Rules that `Fleet` has to enforce

These rules do not depend on the good behaviour of the other side:

- **An operation must belong to the role.** Only the manager may use `graph` and `ack`.
- **A reply must come from the program that was asked.** The table of open requests stores the target, and a reply from another program is ignored.
- **One open request of each kind.** The flags in the worker are a service for JavaScript. The launcher keeps its own.
- **One open request per window.** A window that sends a second one loses its connection.
- **The log is cleaned.** Characters outside of printable text are replaced, lines are cut at 4,096 bytes, and a program that writes too fast loses lines.

### 7.3 Life of a process

```text
           graph names it               socket closed or process ended
  absent -----------------> running ------------------------------> ended
     ^                         |                                      |
     |                         | graph no longer names it             | report 'exited'
     |                         v                                      v
     +------------------- cgroup.kill <------------------------- manager decides:
                                                                 restart once, then stop
```

`cgroup.kill` ends all processes of a group at once. Without cgroups, the launcher ends the outer `bwrap`, and `--die-with-parent` ends the rest.

### 7.4 Closing is not crashing

`display` learns why a window ended and says so. It writes `closed ID` if the person closed the window and `crashed ID` otherwise. Ctrl+Q is handled inside `blink_app`, which now sends a message `QUIT` before it ends. After `closed`, the launcher asks the manager to stop the application. After `crashed`, it reports the end as before, and the manager repairs it once.

### 7.5 Measured memory

`memory.stat` splits the memory of a group into kinds. The report uses the sum of `anon`, `shmem` and `kernel`. It leaves out the cache of files, because the kernel charges a program file of 121 MB to whichever group reads it first, and it can drop this cache at any time.

The guest also reports **capabilities**, references to kernel objects. Linux has no equal. The report contains the number of open file descriptors instead, which is the closest relative, and the documentation of Monitor has to say so.

## 8. Reference

### 8.1 Functions of V8 used by `fleet_worker`

| Function | Purpose |
|---|---|
| `v8::platform::NewSingleThreadedDefaultPlatform` | run without helper threads |
| `udata_setCommonData` | give ICU, the library for languages, its data from memory |
| `v8::Isolate::New` | one engine with its own heap |
| `ResourceConstraints::set_max_old_generation_size_in_bytes` | let V8 collect garbage before the group reaches its limit |
| `v8::Function::New` | make the C++ function `host` visible in JavaScript |
| `Isolate::PerformMicrotaskCheckpoint` | continue promises |
| `v8::TryCatch` | obtain an exception with its line |

`js_services/src/app/js_service/main.cc` shows the same steps in the guest.

### 8.2 Functions of SQLite used by `fleet_records`

| Function | Purpose |
|---|---|
| `sqlite3_auto_extension` | run a function for each new connection |
| `sqlite3_progress_handler` | interrupt a statement after a deadline |
| `sqlite3_hard_heap_limit64` | limit the memory of SQLite |
| `sqlite3_limit` | already used by `database.h` against `ATTACH` |

### 8.3 Files

| File | Role | Change |
|---|---|---|
| `services/js/runtime.js` | runtime of manager and workers | none |
| `workspace/studio/fleet/*.js` | manager, policy, worker | none |
| `services/include/database.h` | rules for data | none |
| `services/include/agent.h` | supplies `host` in the guest | none, for comparison |
| `services/linux/frame.h` | frames | new |
| `services/linux/filter.h` | seccomp filters | new |
| `services/linux/worker.cc` | `fleet_worker` | new |
| `services/linux/records.cc` | `fleet_records` | new |
| `host/processes.mjs` | sandboxes, cgroups, frames | new |
| `host/fleet.mjs` | rules and routing | parameters, checks |
| `host/records.mjs` | database for `dev.mjs` | forbid `ATTACH` |
| `host/native.mjs` | launcher | use processes |
| `blink/linux/display.cc`, `app.cc`, `wire.h` | windows | group, `QUIT`, filter |

## 9. Implementation plan

Each phase ends with a state that works and can be committed.

**Phase 1: close the hole in the database.** Forbid `ATTACH` in `records.mjs` and check the sender of a reply in `fleet.mjs`. Add a test for each to `host/test.mjs`. Both tests must fail before the change.

**Phase 2: run programs outside of Node.** Write `frame.h`, `worker.cc` and `records.cc`. Give `Fleet` its parameters and write `processes.mjs` without limits. Run the existing application tests with processes.

**Phase 3: limits.** Create the scope and the groups, end processes through them, and send measured memory to the manager.

**Phase 4: filters.** Install a filter in all three programs. Run all tests in a strict mode, in which a forbidden call ends the process, so that a missing entry cannot go unnoticed.

**Phase 5: windows.** Separate closing from crashing, allow one request per window and clean the log.

**Phase 6: attack it.** A hostile program takes the place of one worker and tries the list in section 10.

## 10. Tests

### 10.1 It still works

The files `host/test.mjs` and `host/test-apps.mjs` contain 37 tests that use the applications like a person. They run with the programs inside of Node today. An environment variable switches them to processes, so that both ways are tested by the same cases.

### 10.2 It resists

| Attack | Expected |
|---|---|
| Open `/etc/passwd`, `/home`, a socket, a new process | refused by the kernel |
| Endless loop in JavaScript | other applications answer as before |
| Fill the memory | only this group ends, and it is restarted once |
| Frame with a size of 4 GB, unknown operation, `graph` from a worker | the process is ended |
| Reply to a request that was sent to another worker | ignored |
| `ATTACH`, endless query, very large result | an error, and other applications can still store data |
| Millions of log lines with control characters | lines are lost, the terminal stays intact |

A test that passes proves little if it cannot fail. For each attack, the same test should be run once against the version before the change or with the protection switched off.

### 10.3 What to measure

- Time from the command to the first frame, before and after.
- Time of one request that stores data, before and after. It now passes four more process switches.
- Memory of each worker, idle, with its application loaded.

## 11. Risks and open questions

- **A filter can be too strict.** A call that is missing in the list may be needed only in rare situations, such as an uncommon character that needs another font. The filter answers with an error instead of ending the process, and the strict mode is for tests.
- **Systems without systemd.** Without delegation there are no limits. The launcher prints a warning and continues, because the sandbox does not depend on it.
- **The launcher is still one thread.** It no longer runs foreign code, but a very large number of messages occupies it.
- **Full disks.** The service limits the size of one file, not the total use of one application.
- **The engine is old.** V8 12.2 lacks later security corrections. The design assumes that it can be broken, but that is no reason to run unknown packages.

## 12. Where to start reading

1. `services/js/runtime.js`, 48 lines. Everything a worker can do goes through it.
2. `workspace/studio/fleet/worker.js`, especially `control`, `port` and `wait`.
3. `host/fleet.mjs`, method `#component`. This is the function that the new processes replace.
4. `js_services/src/app/js_service/main.cc`, struct `Engine`, and `services/include/agent.h`, function `send`. This is the guest's version of the program you are going to write.
5. `blink/linux/app.cc`. It is the same kind of program for windows and already uses descriptor 3.

## 13. What the implementation changed

The plan was carried out in the commits `2ae95dc` to `1f2cdd8`. These points differ from the text above or were found on the way:

- **Commands of `display`.** A window has a number, which is never used again, in addition to the name of its application. With names alone, a new window was lost while the old one was still closing.
- **A second time limit for SQL.** SQLite does not look at the time inside of one instruction. The launcher sends one request at a time and replaces the service if there is no answer after three seconds.
- **The memory limit of SQLite is set for each request.** An application can change it for the whole process with a `PRAGMA`.
- **`pkey_mprotect` belongs to the allowed calls.** V8 uses it to protect generated code.
- **Requests to a stopped worker are answered** with an error. Before, a window could wait forever.
- **Tests.** `host/test-fleet.mjs` runs both ways, and `host/test-attacks.mjs` contains the attacks. Section 10.3 is answered in the diary, step 5.
