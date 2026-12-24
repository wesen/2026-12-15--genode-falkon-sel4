---
Title: How the Fleet desktop runs as Linux processes
Ticket: GENODE-065
Status: active
Topics:
    - genode
    - linux
    - blink
    - v8
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles:
    - Path: abs:///home/manuel/code/others/sculpt-lab/g65/repos/base-linux/src/core/ram_dataspace_support.cc
      Note: Where memory comes from
    - Path: abs:///home/manuel/code/others/sculpt-lab/g65/repos/base-linux/src/lib/base/ipc.cc
      Note: RPC over Unix sockets
    - Path: abs:///home/manuel/code/others/sculpt-lab/g65/repos/base-linux/src/lib/base/region_map_mmap.cc
      Note: Region maps inside the component
    - Path: abs:///home/manuel/code/others/sculpt-lab/g65/repos/gems/experiments/blink/pool/pool.cc
      Note: What Blink expects from managed memory
    - Path: abs:///home/manuel/code/others/sculpt-lab/g65/repos/gems/sculpt/deploy/fleet
      Note: Component graph in the guest
ExternalSources: []
Summary: Explains Genode components, RPC, capabilities and memory on Linux, and designs the fixes and the start script that run the Fleet desktop as ordinary Linux processes.
LastUpdated: 2026-12-23T20:03:58.000489739-05:00
WhatFor: Onboarding an engineer who will build, debug or extend the Linux version of the Fleet desktop.
WhenToUse: Before changing base-linux, the managed-memory code in Blink, or the Linux start script.
---

# How the Fleet desktop runs as Linux processes

The Fleet desktop is a set of small programs that normally run on Genode inside a virtual machine. Each application has a V8 worker for its logic and, if it has a window, a second program that renders React in Blink. This guide explains how to run the same programs directly on a Linux host. They stay separate processes, and they keep using Genode's own remote procedure calls to talk to each other.

After reading it you should be able to say which process does what, follow one request from a button to the disk, explain where a page of memory comes from, and start on the implementation in section 9.

The guide describes code at revision `f74d0f7` of the `sculpt-source` branch. It marks three kinds of statement. **Today** means the code does this now. **Measured** means a script in this ticket produced the number. **Proposed** means the work described in section 9 has to make it true.

## 1. What we want, and what already works

A developer changes the desktop, builds a disk image, and boots it in QEMU to see the result. On Linux the same programs could start in seconds, and `strace`, `perf` and `gdb` would work on each of them. The aim is one command that opens the whole desktop in an ordinary window:

```text
tool/fleet-linux start
```

The programs must remain the ones that run in the guest. If the Linux version needed its own build of Blink or V8, a result on Linux would say little about the guest, and the 81-minute Blink build would be needed twice.

Three experiments show that this is realistic. All of them used program files copied unchanged from the current desktop image.

| Experiment | Result | Script |
|---|---|---|
| Four V8 workers: store, console, notices and a test client | The test client saved a record, read it back and received the notification | `scripts/03-probe.sh IMAGE DIR workers` |
| One Blink window on the original Linux layer | It stopped before the first frame, without a message | `scripts/03-probe.sh IMAGE DIR blink` |
| One Blink window with one missing function added | It rendered HTML and ran JavaScript | same, with `BUILD=` set to a patched build |

So communication works, and the difficulties are in memory. Sections 2 to 5 explain the system well enough to see why. Section 6 lists what is missing.

## 2. Genode in the terms this project uses

### 2.1 Components, sessions and capabilities

Genode has no global file system, no process list and no ambient permissions. A running program is called a **component**. It can only use what another component gave it.

What gets passed around is a **capability**: a reference to one object inside some other component, together with the right to call it. A component cannot make one up. It receives capabilities from its parent at start and later as arguments or results of calls.

A component gets service through a **session**. It asks its parent for, say, a `Report` session with the label `call`. The parent decides which component provides it, forwards the request, and passes back a capability to the new session object. From then on the two components talk directly.

That decision is written down in a configuration file. This is the actual rule for the Notes window, shortened:

```text
+ start notes_ui | ram: 704M | caps: 2048
  + binary blink_window
  + route
    + service Report | label: call | + child notes
    + service Gui                  | + parent
```

It starts the program `blink_window` under the name `notes_ui`. When that program asks for a report session called `call`, it reaches the component `notes`. When it asks for a window, the request goes up to the parent. Every other request has to match another rule, or it is refused.

### 2.2 Who starts whom

The first component is **core**. Only core controls memory and processes. It also serves the files that were present at boot. Core starts **init**, a program that reads a configuration like the one above and starts further components. An init can start another init, which is how the desktop groups its applications.

```text
core
 └─ init                          reads the top-level configuration
     ├─ timer, nitpicker, ...     screen, input and time
     ├─ wm                        an init with the window manager
     ├─ shell                     blink_window drawing the desktop itself
     ├─ records                   the database
     ├─ manager                   a V8 worker that decides which apps run
     └─ fleet                     an init whose configuration comes from manager
         ├─ notes                 js_service: the logic of Notes in V8
         ├─ notes_ui              blink_window: the view of Notes in Blink
         └─ ...                   one or two components per application
```

### 2.3 Three standard ways to exchange data

Most of the desktop is built from three services. You will meet them in every configuration file.

- **ROM** delivers read-only data. The client gets a dataspace with the content and a signal when there is a new version. Program files, configurations and scripts all arrive this way.
- **Report** is the opposite direction. The client owns a shared buffer, writes into it and calls `submit(length)`. A small server named `report_rom` turns reports from one component into ROMs for another.
- **Signals** wake up another component without carrying data. The receiver then looks at the shared state and decides what to do. Several signals can be merged into one. Linux has signals too, such as `SIGSEGV`, and they are something else. This guide says *Linux signal* when it means those.

The project also uses Report sessions for request and response between a view and its worker. The client writes a JSON request, submits it, waits for a signal and reads the answer from the same buffer. The code is in `services/include/channel.h`, and a message can have up to 65,536 bytes.

### 2.4 Memory is an object too

A **dataspace** is a piece of memory with a capability. A component allocates one from core with `alloc_ram(size)`. It becomes visible only after the component **attaches** it to its address space. Two components share memory by attaching the same dataspace.

A **region map** is a table that says which dataspace appears at which address. Every component has one for its own address space. A component can also create additional region maps and attach such a map as if it were memory. This is called a **managed dataspace**. It starts empty, and its owner fills it piece by piece:

```text
address space of the component
┌──────────────┬────────────────────────────────────┬─────────┐
│ program      │ managed dataspace, 1 GiB of range  │ stack   │
└──────────────┴───────┬────────────────────────────┴─────────┘
                       │ described by its own region map
          ┌────────────▼───┬───────────┬──────────┬──────────┐
          │ dataspace A    │ empty     │ A again  │ empty    │
          │ 128 KiB        │ no access │          │          │
          └────────────────┴───────────┴──────────┴──────────┘
```

Two properties matter later. The range can be far larger than the memory in it. And an access to an empty part is not necessarily an error: the owner can register a **fault handler**. Then the accessing thread is paused, the handler receives a signal, attaches memory at the missing address, and the thread continues. Our Blink build uses both properties.

## 3. How Linux carries this

Genode was designed so that only the lowest layer knows the kernel. That layer is in `repos/base-<kernel>`. The desktop in QEMU uses `base-hw`, where Genode's core contains its own kernel. This project uses `base-linux`.

A normal component contains no kernel-specific code. It is linked against `ld.lib.so`, and that library contains the system calls. Exchange the library and core, and the same file runs on another kernel. This is why the experiments could use program files from the disk image.

| Part | In the guest | On Linux |
|---|---|---|
| core | kernel and core in one image | `core-linux`, an ordinary process |
| `ld.lib.so` | `ld-hw.lib.so` | `ld-linux.lib.so` |
| timer | uses the timer in the kernel | `linux_timer`, uses `nanosleep` |
| all other programs | from the package | the same file |

### 3.1 Processes

When init starts a component, core creates a Linux process and calls `execve` with the file `ld.lib.so`. This library is also the loader: it requests the actual program as a ROM and maps it. The process shows up in `ps` with a name such as `[Genode] init -> notes_ui`. The 135 MB Blink program is mapped from Linux's file cache, so six windows share one copy of its code.

Just before the program's own code runs, the loader installs a **seccomp** filter (`binary_ready_hook_for_platform` in `src/lib/base/runtime.cc`). This Linux feature limits a process to a list of system calls, and the process cannot remove it again. A component can use its existing sockets, map memory and create threads. It cannot call `open`, `socket` or `connect`. A forbidden call ends the process. The list is in `tool/seccomp/seccomp_bpf_compiler.h`, and any new system call in `ld.lib.so` has to be checked against it.

This matters for the claim that capabilities protect anything. All components run under your user account, and Linux itself would let that account open any of your files. The filter is what takes this away. Two programs are exceptions, because they need Linux libraries: the screen driver `fb_sdl` and the clock `linux_rtc`. They are called **hybrid** components. They are started without Genode's loader, so they run without the filter.

### 3.2 A call between two processes

On Linux a capability is a file descriptor of a Unix socket plus a number that identifies the object. Linux can pass descriptors from one process to another inside a message, and only the kernel can create such a copy. That gives capabilities their two properties: they can be handed over, and they cannot be guessed.

This is what happens when the view of Notes calls its worker. The code is in `repos/base-linux/src/lib/base/ipc.cc`.

```text
notes_ui                                   notes
   │                                          │ epoll_wait on all its sockets
   │ socketpair() → reply_a, reply_b          │
   │ sendmsg(notes_socket,                    │
   │         "submit 212 bytes", [reply_b]) ─►│ recvmsg → request and reply_b
   │ recvmsg(reply_a) … waits                 │ runs Report::submit(212)
   │                                          │
   │◄──────────────────────── sendmsg(reply_b, result)
   │ close(reply_a), close(reply_b)           │ waits for the next request
```

Reduced to its essentials:

```text
call(target, message):
    a, b = socketpair()
    sendmsg(target.socket, header + message,
            descriptors = [b] + sockets of all capabilities in message)
    answer = recvmsg(a)                 # blocks until the server replied
    close(a); close(b)
    return answer, capabilities made from received descriptors

serve():
    loop:
        socket = epoll_wait(all sockets of my objects)
        request, descriptors = recvmsg(socket)
        object = my_objects[socket]
        result = object.dispatch(request)
        sendmsg(descriptors[0], result)
```

The JSON text itself is not in the message. It is already in the shared report buffer. The call only carries its length.

**Measured:** a call to another process and back takes about 15 µs on the idle host, and took about 41 µs while other builds were running. Both times come from `scripts/probe/rpc_time/main.cc`. We have no matching number for base-hw yet, so this guide makes no claim about which is faster.

### 3.3 Memory

For every dataspace, core creates a file in `/tmp/genode-<uid>/`, sets its size and deletes its name right away. The open descriptor keeps it alive. A component that attaches the dataspace asks core for that descriptor and calls `mmap` with `MAP_SHARED`. The code is in `src/core/ram_dataspace_support.cc` and `src/lib/base/region_map_mmap.cc`.

There is one important difference to other kernels. On base-hw, core owns every region map and updates page tables itself. A Linux process can only change its own address space. So on Linux a region map is an object **inside the component**. When a program opens an `RM` session, the library notices this and creates the session locally. Core never hears of it.

```text
base-hw                                    Linux
component ──RPC──► core: region map        component: region map (in ld.lib.so)
                   core: page tables           │ asks core for descriptor and size
                                               └─► mmap() in its own process
```

A managed dataspace becomes a range reserved with `PROT_NONE`, which means no access. Attaching memory to it replaces part of that range by `mmap` with `MAP_FIXED`. Detaching puts the `PROT_NONE` range back.

## 4. The desktop, process by process

### 4.1 What each component does

| Component | Program | Task |
|---|---|---|
| `nitpicker` | same | Combines all windows to one picture and assigns input events |
| `wm` | `init`, `report_rom`, `wm` | Gives applications virtual windows and publishes the window list |
| `shell` | `blink_window` | Draws the desktop, places windows, and offers Atlas and Tiles |
| `records` | same | Stores versioned records in files |
| `manager` | `js_service` | Knows the installed applications and writes the configuration of `fleet` |
| `fleet` | `init` | Starts and stops applications according to that configuration |
| `notes`, `files`, ... | `js_service` | Application logic in V8, without a window |
| `notes_ui`, ... | `blink_window` | React in Blink, with V8 inside for the view |

`js_service` and `blink_window` both contain V8, but they are different builds. The worker uses the standalone V8. The window uses the one that belongs to Chromium.

### 4.2 One request from the button to the disk

You change a note and press Save. These are the steps on Linux:

1. The mouse click reaches the SDL window. `fb_sdl` reports it to `event_filter`, which passes it to `nitpicker`.
2. `nitpicker` finds the window under the pointer and puts the event into that session's shared input buffer. A signal wakes up `notes_ui`.
3. Blink dispatches the click. The React handler calls the worker with a JSON request, and the native code copies it to the report buffer and calls `submit`.
4. `notes` runs the handler in V8. It sends its own request to `records` through another report session.
5. `records` compares the version, writes a file through its file-system session, and answers with the new version. On Linux the file-system server is `lx_fs`, which uses a directory of the host.
6. The answers travel back. React draws the new state, and Blink writes pixels to a dataspace shared with `nitpicker`.

Every arrow between two components here is either an RPC as in section 3.2 or a signal, and every larger piece of data is in shared memory. Nothing in this chain depends on the kernel.

### 4.3 Which parts have to be replaced

A few components drive hardware or belong to Sculpt, the system around the desktop. They need a counterpart:

| In the guest | On Linux | State |
|---|---|---|
| display and USB drivers | `fb_sdl` | exists, used in the experiment |
| `system_rtc` with `pc_rtc` | `linux_rtc` | exists, not tried yet |
| disk, partition and file-system servers | `lx_fs` with one directory | exists, not tried yet |
| `studio_serial`, the serial port for installing apps | a server with a Unix socket | has to be written |
| network driver and `nic_router` | off at first, `linux_slirp_nic` later | exists, needs the `libslirp` headers |
| Sculpt's manager, model and deployment | the start script | has to be written |

## 5. How V8 and Blink use memory

V8 needs large address ranges and little memory. It reserves space for a heap and requests parts of it as objects are allocated. It also creates machine code at run time, so some of its memory must be executable. The libc layer implements both on top of managed dataspaces. The workers ran without any change, so this part works on Linux.

Blink adds three mechanisms of our own.

**The pool.** Chromium's allocator, PartitionAlloc, wants one range of 512 MiB at an address that is a multiple of 512 MiB. `blink/pool/pool.cc` creates a managed dataspace of almost 1 GiB and uses the aligned part. Memory comes from core in pieces of 128 KiB. Each page of 4 KiB is attached individually, because Genode can only detach whole attachments and Chromium returns single pages:

```text
enable(first, end):                       # Chromium wants to use these pages
    for page in first .. end:
        piece = pieces[page / 32]  or  alloc_ram(128 KiB)
        region_map.attach(piece, offset = (page % 32) * 4 KiB, at = page * 4 KiB)
```

A window with 40 MiB in the pool would therefore have about 10,000 attachments. **Measured** after the implementation: Tasks with 100 rows and 100 changes has 1,000 to 1,150. Most of its memory belongs to V8, which attaches 128 KiB at once.

**The codec tables.** FFmpeg has about 4 MiB of tables that a desktop window hardly ever reads. A linker script places them at a fixed address without content. `table_pages.h` attaches a managed dataspace there and registers a fault handler. A page is allocated when it is first touched.

**Shared zero pages.** The same header, `services/include/sparse_memory.h`, has a second mode that so far only our tests use. A read of an empty page attaches one common page of zeros, read-only. The first write causes a second fault. The handler detaches the zero page and attaches a page of its own. This mode only works if the fault tells *read* from *write*, so the Linux version should support that from the start.

## 6. What is missing on Linux

Five things stand between the experiment and a desktop. They were found by reading the source and by the experiments. The first one stopped Blink, and the others follow from section 5.

### 6.1 Extra quota for a local session never arrives

`pool.cc` donates memory to its `RM` session with `rm.upgrade(...)`. The library handles creating and closing such a session locally, but not upgrading it. The request goes to init, which does not know the session and never answers. Blink waits forever.

### 6.2 At most 4,096 attachments

`Region_registry` is an array of 4,096 entries, and it is part of every region map. The pool needs one entry per page, so it fails after 16 MiB. The array is also searched from start to end for every operation. The test page stayed below the limit. An earlier version of this guide said that a React application would not. This was wrong. All applications tested so far stay below it, see step 7 of the diary.

### 6.3 Four calls to core for each page

To attach a page, the library asks core for the size of the dataspace twice, then whether it is writable, then for the descriptor. That is about 60 µs per page on the idle host, or 0.6 s for 40 MiB, spent on answers that do not change.

### 6.4 Faults end the program

`Region_map_client::fault_handler()` does nothing on Linux, and a comment says that faults are never delivered. A read of a codec table touches the `PROT_NONE` range, Linux sends `SIGSEGV`, and the handler in `thread_env.cc` prints a message and ends the process. The desktop would work until something reads one of these tables.

### 6.5 Dataspaces are files on disk

`/tmp` is on an ext4 disk on this host. Linux writes changed pages of the deleted files back to it, although nobody can ever read them again. Two instances of core also use the same file names. If they start at the same time, one can open the file of the other. The probe scripts avoid this by running one after the other.

### 6.6 A limit to watch: open files

This user account may have 8,192 open files per process, and the limit cannot be raised without the administrator. A capability in core needs a pair of sockets, and a dataspace needs a file as well. **Measured** with one Blink window: 1,155 descriptors in core and 218 in the window itself. The desktop should fit, but the start script has to measure and report this.

Core also has a fixed total of 20,000 capabilities to distribute. `fleet` alone is configured with 22,528 and the shell with 7,952. These are upper bounds for accounting, not what is used, but init refuses to give away more than it has.

## 7. Design

### 7.1 Decision: use Genode's Linux layer

| Alternative | Why not |
|---|---|
| Replace the RPC in V8 and Blink by gRPC, D-Bus or pipes | We would maintain a second version of every service, window and memory interface |
| Start all of Sculpt on Linux | It would bring its own manager, depot and copies of all program files into RAM. A start script needs a tenth of it |
| Keep only QEMU | No Linux tools for single components, and a disk image for every change |

**Decision:** fix `base-linux` and leave all programs above it unchanged. The fixes then help every Genode program with managed dataspaces. The cost is a small difference to upstream Genode that has to be carried or offered there.

### 7.2 Decision: memory from `memfd_create`

`memfd_create` returns a descriptor for memory without a name and without a disk. It can be sized, mapped and passed on like the file today. Only core calls it, and core has no system-call filter. If the call is missing, core uses the old file.

```text
export_ram_dataspace(ds):
    fd = memfd_create("genode-ram", MFD_CLOEXEC)
    if fd < 0:  fd = create_and_unlink_file()      # as today
    ftruncate(fd, ds.size)                         # reads as zeros, uses no memory yet
    ds.fd = fd
```

### 7.3 Decision: a tree instead of an array

The registry becomes a balanced tree sorted by start address. Genode has one in `util/avl_tree.h`. Entries come from blocks that the registry maps for itself, because the component's heap is itself built on the region map. Adding, finding and removing then take logarithmic time, and the number of entries is limited only by memory.

Regions never overlap, so one search is enough to find both a conflict and the region that contains an address. The second kind of search is new, and the fault handler needs it. Each entry also remembers whether it was attached writable and executable.

### 7.4 Decision: one call per attachment

`Linux_dataspace` gets a new function that returns descriptor, size and write permission together:

```cpp
struct Map_info { size_t size; bool writeable; };
virtual Untyped_capability map_info(Map_info &) = 0;
```

Keeping the descriptor in the component would save the call completely. But an open descriptor keeps the memory alive, and `free_ram` would no longer give anything back. So the library asks every time.

### 7.5 Decision: deliver faults through `SIGSEGV`

Linux reports an invalid access to the thread that made it, as the Linux signal `SIGSEGV`. The process can install a function for it. This function receives the address, and on x86-64 also whether the access was a write. When it returns, the processor repeats the instruction. That is enough to build what other kernels do:

```text
thread that touches the page            thread with the fault handler
────────────────────────────            ─────────────────────────────
*p = 1
  SIGSEGV
  on_fault(address, write):
    lock region maps
    m = managed dataspace at address
    if none, or no handler: end program
    if a region now allows this access:
        unlock, return ───────────► instruction is repeated
    add {offset, type} to m.waiting
    unlock
    send Genode signal ───────────────► handle():
    sleep                                 f = m.fault()
                                          ds = alloc_ram(4 KiB)
                                          m.attach(ds, at = f.addr)
                                            lock, mmap, add region,
                                            remove matching waiters
    ◄──────────────────────────────────     and wake them, unlock
  return
*p = 1  succeeds
```

Four details decide whether this is correct.

- **The check under the lock.** Another thread may have attached the page between the access and the signal. Without the check, the thread would wait for something that has already happened.
- **The stack.** The existing functions for Linux signals run on an *alternative signal stack*, and Genode gives Linux the thread's own primary stack for that. This is fine for a program about to end. But libc runs application code on a second stack, while the first one still holds live data. A handler that returns must not write there. So the handler for `SIGSEGV` runs on the stack in use. The price is that a stack overflow ends the program without the usual message.
- **No library lock.** The waiting thread sleeps on a variable of its own, with the Linux call `futex`, which blocks until another thread changes the variable. It may have been interrupted anywhere, even inside a mutex, and must not depend on that state.
- **Accesses by Linux itself.** If a system call gets a pointer to an empty page, Linux returns the error `EFAULT` and sends no signal. Genode's own code passes only stack and ordinary memory to system calls. The limitation has to be documented.

`userfaultfd` is the Linux interface made for this purpose. It fills a missing page by copying data into it. We need to map a page of an existing shared dataspace, and the system-call filter would have to allow it. For our purpose the signal is simpler.

### 7.6 Decision: a generated directory and one configuration

On Linux, core serves files only from its current directory and by the last part of their name. The start script therefore creates a directory with symbolic links to all program and data files, plus one configuration for the outer init.

Several packages use the same file name for different content. The shell and Notes both have an `index.html`, for example. The script gives such files a prefix and adds a route:

```text
+ start shell | ram: 2G | caps: 7952
  + binary blink_window
  + route
    + service ROM | label: index.html | + parent | label: shell.index.html
```

The configuration takes the role of Sculpt's deployment. It names the same components as `repos/gems/sculpt/deploy/fleet` with the same routes between them. The replacements from section 4.3 are the only difference:

```text
        your Linux desktop
              │ SDL window, 1920 × 1080
         ┌────▼────┐    ┌──────────────┐    ┌───────────┐
         │ fb_sdl  ├───►│ event_filter ├───►│ nitpicker │◄──┐
         └────▲────┘    └──────────────┘    └─────┬─────┘   │ picture, input
              └────────── finished picture ───────┘         │
                                                         ┌──┴──┐
   ┌──────────┐   window list, focus, views              │ wm  │
   │  shell   │◄────────────────────────────────────────►│     │
   └──────────┘                                          └──▲──┘
   ┌──────────┐  configuration  ┌──────────────────────┐    │ windows
   │ manager  ├────────────────►│ fleet                ├────┘
   └────┬─────┘                 │  notes ◄──► notes_ui │
        │ requests              │  files ◄──► files_ui │
        ▼                       └──────────┬───────────┘
   ┌──────────┐      requests              │
   │ records  │◄───────────────────────────┘
   └────┬─────┘
        ▼
   ┌──────────┐
   │  lx_fs   │──► state/ on your disk
   └──────────┘
```

Only one directory of the host is visible to the desktop, and only for `records`. The start script creates it.

## 8. API reference

These are the interfaces you will touch or call. Paths are relative to the repository.

| Interface | Important functions | File |
|---|---|---|
| `Parent` | `session`, `upgrade`, `close` | `repos/base/include/parent/parent.h` |
| `Local_parent` | the same, for sessions inside the component | `repos/base-linux/src/include/base/internal/local_parent.h` |
| `Pd_session` | `alloc_ram(size)`, `free_ram(ds)`, `submit(signal)` | `repos/base/include/pd_session/pd_session.h` |
| `Rm_session` | `create(size)`, `destroy(map)` | `repos/base/include/rm_session/rm_session.h` |
| `Region_map` | `attach(ds, attr)`, `detach(at)`, `fault_handler(signal)`, `fault()`, `dataspace()` | `repos/base/include/region_map/region_map.h` |
| `Linux_dataspace` | `fd()`, `fname()`, proposed `map_info()` | `repos/base-linux/src/include/linux_dataspace/linux_dataspace.h` |
| `Report::Session` | `dataspace()`, `submit(length)`, `response_sigh(signal)` | `repos/os/include/report_session/report_session.h` |

An attachment is described by `Region_map::Attr`:

| Field | Meaning |
|---|---|
| `size`, `offset` | Part of the dataspace. Size 0 means all of it |
| `use_at`, `at` | Desired address. Required inside a managed dataspace |
| `writeable`, `executable` | Permissions. A read-only dataspace stays read-only |

`fault()` returns the type (`NONE`, `READ`, `WRITE`, `EXEC`) and the offset in the managed dataspace of one waiting thread. A handler calls it in a loop until it returns `NONE`, because one signal can stand for several faults.

## 9. Implementation plan

The work is on the branch `genode-065-linux` in the worktree `/home/manuel/code/others/sculpt-lab/g65`. Each phase ends with a check that can fail.

### Phase 1: memory without artificial limits

1. Add `Local_parent::upgrade`.
2. Replace the array in `region_registry.h` by the tree.
3. Add `map_info` and use it in `Region_map_mmap::attach`.
4. Create dataspaces with `memfd_create`.
5. Correct the address calculation when a managed dataspace is attached that already has content. The code adds the offset inside the dataspace to the address, which is wrong for every offset other than zero.
6. Raise core's total number of capabilities.

**Check:** a new test program in `repos/base-linux/src/test/managed_ds`. It upgrades a local session, makes 20,000 attachments, compares their content, detaches every second one and verifies the rest. It also attaches a prepared map with an offset. The original version must fail, the new one must pass.

### Phase 2: page faults

1. Add a signal binding that passes address and context to the handler.
2. Implement waiting, waking and `fault()` in `Region_map_mmap`.
3. Connect `Region_map_client::fault_handler`.

**Check:** the same program tests reads and writes on empty pages, the change from the zero page to a private page, eight threads on the same pages, a fault on a second stack, and a real invalid access. The last one must still end the program.

### Phase 3: the desktop

1. Write `tool/fleet-linux`. It creates the directory and the configuration, and starts core.
2. Bring up the components in this order: screen, `wm` and `shell`; then `records` with `lx_fs`; then `manager` and `fleet`.
3. Stop all processes that belong to the instance when it ends, and only those.

**Check:** in an invisible X server, the shell appears, Notes opens, and a note saved in one run is there in the next.

### Phase 4: installing applications

Write a small hybrid server with a terminal session on one side and a Unix socket on the other. The existing tool `workspace/studio/deploy.py` then works without change.

**Check:** an application is installed, updated and removed while the desktop runs.

### Phase 5: measure and document

Record start time, memory per process, attachments, open files and the time for a call. Compare with the guest only where the same thing was measured in both.

## 10. Tools for debugging

```bash
ps -ef | grep '\[Genode\]'                   # one process per component
grep -c . /proc/PID/maps                     # number of mappings
grep -E 'RssShmem|RssAnon' /proc/PID/status  # memory from core, private memory
ls /proc/PID/fd | wc -l                      # sockets and dataspaces
```

`scripts/04-processes.sh` prints these values for all components. This host does not let `strace` or `gdb` attach to a running process. Start core under `strace -f` instead, with a filter such as `-e trace=mmap,memfd_create`, and limit the time.

These symptoms came up during the experiments:

| Symptom | Cause |
|---|---|
| `no route to service` | A rule is missing, or two rules were written on one line |
| A component is silent and never starts | It waits for a ROM from the wrong server. In a default route, `parent` has to come before `any-child` |
| Blink prints `resource pack has no HTML stylesheet` | Program and `.pak` files come from different builds |
| `symbol not found: OPENSSL_memory_alloc` | Harmless. It also appears in the guest |

## 11. Risks and open questions

- **Speed of the pool.** One call per page may still be too slow for large pages. The next step would be to attach longer runs in `pool.cc`, but that means a new Blink build.
- **Linux signals on the stack in use.** Linux saves all registers there. A thread with a very small stack may not have room for them, which takes several KiB with AVX-512. The test uses the same stack size as our fault thread.
- **Isolation is weaker than in the guest.** All components depend on the Linux kernel and on the filter. The Linux version is for development. It is not a replacement for the guest when you test security.
- **Behaviour can differ.** Scheduling and priorities are up to Linux. Test timing problems in the guest as well.

## 12. Where to start reading

1. `repos/base-linux/src/lib/base/ipc.cc`: `ipc_call` and `ipc_reply_wait` are section 3.2 in code.
2. `repos/base-linux/src/lib/base/region_map_mmap.cc`: `attach` with its numbered cases.
3. `repos/base-linux/src/core/ram_dataspace_support.cc`: 70 lines on where memory comes from.
4. `repos/gems/experiments/blink/pool/pool.cc` and `services/include/sparse_memory.h`: what our programs expect.
5. `repos/gems/sculpt/deploy/fleet` and `repos/gems/experiments/workspace/studio/fleet/policy.js`: the desktop as configuration.

To see something running before you change anything, use the worker experiment. It takes about ten seconds after the first build:

```bash
cd /home/manuel/code/others/sculpt-lab/g65
T=/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4/ttmp/2026/12/23
T=$T/GENODE-065--run-the-fleet-desktop-as-linux-processes-with-genode-rpc
export PREPARED=/home/manuel/code/others/sculpt-lab/source DEPOT=$PREPARED/depot
$T/scripts/03-probe.sh DESKTOP_IMAGE $T/sources/local/probe workers
```
