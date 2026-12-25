---
Title: Implementation diary
Ticket: GENODE-069
Status: active
Topics:
    - linux
    - genode
    - sandbox
DocType: reference
Intent: long-term
Owners: []
RelatedFiles:
    - Path: repo://ttmp/2026/12/24/GENODE-069--linux-kernel-layer-for-capabilities-and-rpc/scripts/02-costs.c
      Note: Cost of a call by mechanism
    - Path: repo://ttmp/2026/12/24/GENODE-069--linux-kernel-layer-for-capabilities-and-rpc/scripts/04-guest.sh
      Note: Starts every guest
    - Path: repo://ttmp/2026/12/24/GENODE-069--linux-kernel-layer-for-capabilities-and-rpc/scripts/06-binder.c
      Note: Why Binder does not fit
    - Path: repo://ttmp/2026/12/24/GENODE-069--linux-kernel-layer-for-capabilities-and-rpc/scripts/07-gcap.c
      Note: Its tests
    - Path: repo://ttmp/2026/12/24/GENODE-069--linux-kernel-layer-for-capabilities-and-rpc/sources/gcap/gcap.c
      Note: The module
ExternalSources: []
Summary: Capabilities and calls between Linux processes through a kernel module, tested in a QEMU guest, step by step.
LastUpdated: 2026-12-24T19:08:28.650202888-05:00
WhatFor: ""
WhenToUse: ""
---

# Diary

Everything here runs in a QEMU guest with KVM. No module was loaded on the laptop. Paths are relative to this ticket. Kernel: Linux 6.18.71, compiled from source with GCC 13.3 (`scripts/01-kernel.sh`).

## Step 1: Import, a guest, and a scheduler that did nothing

I imported the guide and the source of CapRPC, read both completely, and ran them in a guest. According to its documentation, neither the kernel module nor the scheduler had ever run. Both run now. The scheduler passed its own test without any effect, because one flag had the value of another kernel release.

### Prompt Context

**User prompt (verbatim):** "Ok, now let's create a new docmgr ticket, and work on something interesting: a layer in the linux kernel to do high performance capability + RPC message passing, as our genode base-linux didn't pan out so well. CImport ~/Downloads/caprpc.tar.gz and ~/Downloads/linux-rpc-guide.md into the ticket, and then tell me what it is about, and how you plan to integrate this into our project."

**Further prompts during the work (verbatim):** "i guess maybe we should test in qemu firrst, right?" and "commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)" and "write a detailed project report for the obsidian vault as a deep dive technical analysis blog post using a textbook writing style (no analogies, see skill). Commit and push the bsidian vault when done (go-go-parc vault). Once you reach a good milestone"

**Assistant interpretation:** Import, understand, test in a guest, and then propose how Genode can use it. Continue with the kernel layer itself.

**Inferred user intent:** Genode on Linux failed because its core process ran out of open files (GENODE-065). A kernel layer for capabilities could remove that limit and make calls cheaper.

**Commit (docs):** 940d728 (unchanged import), 021d561 (guest and first patch)

### What I did

- `sources/caprpc.tar.gz` (SHA-256 `8bddabc3…`) and `sources/linux-rpc-guide.md` (`c62bd177…`), unpacked in `sources/caprpc`.
- `scripts/01-kernel.sh` builds a guest kernel, `scripts/04-guest.sh` starts a guest without disk and network.
- `scripts/patches/01-head-flag.patch` corrects the flag, and the test now demands an effect.

### Why

An error in a module can bring down the whole machine. A guest can be thrown away.

### What worked

- `make check` on the laptop: all tests that need no privileges pass.
- The module compiled and passed its own test in the guest at the first attempt.
- After the correction, with a competitor on the same processor (`sources/runs/suite-head-flag.log`):

| Policy | Median | Peer ran next |
|---|---|---|
| fifo, without preference | 2000 µs | 0 of 224 |
| head, before the correction | 2000 µs | 0 of 224 |
| head, after the correction | 3.7 µs | 180 of 224 |

The other 44 are the limit that protects the competitor from starving.

### What didn't work

- First run in the guest: `/build/caprpc-scx: error while loading shared libraries: libbpf.so.1`. My script had set `LD_LIBRARY_PATH` for pahole, and `ldd` used it while the archive was packed.
- The archive reported `PASS: live scheduler, nested accounting, quota gating, detach and restart` although `class_adjacent` was 0 of 224. Its test counted requests for the front of the queue, not their effect. `SCX_ENQ_HEAD` was `1 << 4` in the source and is `1 << 16` in 6.18.71.
- My first correction had no effect either. The second argument of `__builtin_preserve_enum_value` must be 1 for the value. 0 asks whether the name exists.
- `docmgr doc add` failed with `context canceled` after 50 s. It read the unpacked kernel, and 232,000 files in the build trees of older tickets for every command. With `local/` in `ttmp/.docmgrignore` it takes 1.4 s.

### What I learned

A scheduler test has to look at what ran next. A test of the requests also passes when the kernel ignores them.

### What was tricky to build

`pahole` is not installed here, and the kernel needs it for its type information. The Ubuntu package can be unpacked without administrator rights.

### What warrants a second pair of eyes

The patch marks its enum with `___kernel`, so that libbpf finds `scx_enq_flags` of the running kernel. A kernel without this name would refuse the program, which is intended.

### What should be done in the future

Report the wrong flag to the author of the archive.

### Code review instructions

`PATCHES=01 scripts/04-guest.sh suite plain`, then `scripts/05-read-suite.py` with the log. About 10 seconds after the kernel is built.

### Technical details

`scripts/01-kernel.sh plain` took 12 minutes on 8 threads and needs 3.4 GB.

## Step 2: What a call costs, and why Binder is not enough

Before planning a kernel layer I wanted to know what it can save. I measured the way Genode makes a call on Linux next to four alternatives. Then I tested Binder, the driver for calls and capabilities that Linux already has, because an existing solution would be better than a new one.

### Prompt Context

**User prompt (verbatim):** see Step 1

**Assistant interpretation:** Find out which part of the problem a kernel layer solves.

**Inferred user intent:** Do not build what already exists.

**Commit (code):** 021d561, ed96364

### What I did

- `scripts/02-costs.c` repeats the system calls of `repos/base-linux/src/lib/base/ipc.cc` and compares them with one kept answer channel, plain sockets, a futex, `/dev/caprpc` and Binder.
- `scripts/03-stress.c` mistreats `/dev/caprpc`.
- `scripts/06-binder.c` tests what Genode needs from capabilities.

### Why

GENODE-065 measured 15 µs for one Genode call and 8,191 open files as the end of the desktop. It was open which part comes from the sockets.

### What worked

Median of three rounds with 30,000 calls each, two processes, 4 bytes (`sources/runs/costs-plain.log`, state of commit 021d561):

| | one CPU | two CPUs | CPU kept busy |
|---|---|---|---|
| futex and shared memory | 1.6 µs | 5.7 µs | 2.0 µs |
| caprpc | 2.0 µs | 5.8 µs | 2.3 µs |
| one kept pair of sockets | 2.2 µs | 6.6 µs | 2.2 µs |
| Binder | 3.5 µs | 8.7 µs | 4.7 µs |
| Genode, answer channel kept | 4.0 µs | 9.5 µs | 4.1 µs |
| Genode as it is | 5.0 µs | 11.1 µs | 5.5 µs |

- `/dev/caprpc` survived the stress test. With six callers it answered 45,347 calls and refused 10,749,936 with `EBUSY`, because it holds one call at a time.
- Binder: 10,000 capabilities need no further open files. They can be passed on, the owner recognizes its own, a guessed handle is refused.

### What didn't work

`BINDER NO    a thread gets the next call while an earlier one is still unanswered`. Genode's `Signal_source_component::wait_for_signal()` calls `omit_reply()` and answers later. One such call of every component is always open in core, while the same thread serves others. Binder gives a thread nothing new until it has answered. It also chooses any free thread of the process, while a Genode object belongs to one entrypoint.

### What I learned

- With the normal Linux scheduler a competitor adds less than 1 µs for most mechanisms. The great effect in Step 1 exists only against the simple queue of the lab. A scheduler of our own is not needed.
- A call between two processors costs about 4 to 6 µs more than on one, whatever the mechanism.

### What was tricky to build

Binder sends reference messages (`BR_INCREFS`, `BR_ACQUIRE`) in between, and a received handle disappears with its message unless `BC_ACQUIRE` keeps it.

### What warrants a second pair of eyes

`genode_call()` and `genode_serve()` against `ipc.cc`. The comparison depends on them.

### What should be done in the future

Measure on the laptop itself, without a guest. The mechanisms without a module need no privileges.

### Code review instructions

`scripts/04-guest.sh costs plain` and `scripts/04-guest.sh binder plain`. `BINDER_FAIL` is the expected end.

### Technical details

Binder in the source: `binder_available_for_proc_work_ilocked()` requires an empty `transaction_stack`, and a reply from another thread ends in `got reply transaction with bad transaction stack`.

## Step 3: gcap, a module with what Genode needs

`gcap` takes the principle of CapRPC, which is a table of handles for each process, a trusted badge and a token for each answer. It adds what Genode needs: a queue, any number of open calls, messages with data and capabilities, withdrawal of single objects, and memory files without open descriptors.

### Prompt Context

**User prompt (verbatim):** see Step 1

**Assistant interpretation:** Build the kernel layer as a prototype for the guest.

**Inferred user intent:** A basis for Genode on Linux that does not end at the sixth application.

**Commit (code):** ed96364

### What I did

- `sources/gcap/gcap.h`: interface with nine operations. `sources/gcap/gcap.c`: the module.
- `scripts/07-gcap.c`: the questions of `06-binder.c`, open calls, memory, crowds, deaths, arguments without sense, and everything at once.

### Why

- One operation answers and waits. This is what an entrypoint does all the time, and it saves a system call.
- The same object always gets the same handle in a table. An owner recognizes its own object by that, without a further rule.
- Memory: every dataspace costs core three open files today, two sockets and the file itself. As an object in the table it costs none.

### What worked

All tests pass on the plain kernel (`sources/runs/gcap-plain.log`), among them 50 open calls answered backwards by one thread, 2,000 pieces of memory without an open file, and 600 calls whose server died or withdrew the object.

### What didn't work

- `modpost: "shmem_file" [gcap.ko] undefined!` The kernel does not export this check. The module accepts regular files instead, which includes memfd. That is needed anyway, since Genode also passes programs and ROM files.
- The first version woke callers with `wake_up_interruptible_sync_poll()`. A caller sleeps in the killable state, which this function does not reach, so every call would have hung. A compile error for a missing constant made me look at that line. It now uses `__wake_up_sync_key()` with `TASK_NORMAL`.

### What I learned

N/A

### What was tricky to build

- Who may touch a message. The caller fills it before it is queued, the server owns it once it has taken the request out of the queue, and the caller again after the state `DONE`, which is written with release and read with acquire. So the content needs no lock.
- Exactly one answer. `xa_erase()` returns the request to one thread only. Every later attempt gets `ESRCH`.
- A dead caller. Its request stays in the table until the server answers. The answer succeeds and is thrown away.

### What warrants a second pair of eyes

- References in `do_call()`, `finish()` and `gcap_release()`.
- A session belongs to an open file. A child that inherits it has the same rights.
- `do_serve()` installs capabilities before it knows whether the last copy to user space succeeds, and takes them back otherwise. Another thread of the same process can use them in between.

### What should be done in the future

- `poll()`, for programs that also wait for other files.
- A limit for each process. Memory is charged to the control group, and a table ends at 262,144 handles.

### Code review instructions

Read `gcap.h`, then the comment at the top of `gcap.c`, then `do_call()`, `do_serve()` and `finish()`. Test: `scripts/04-guest.sh gcap plain`, about 15 seconds.

### Technical details

Messages of up to 512 bytes lie in the request itself, longer ones up to 8,192 bytes are allocated. Up to four capabilities, as in `Msgbuf_base::MAX_CAPS_PER_MSG`.

## Step 4: Debug kernel, planted faults and quiet measurements

Tests that pass prove little about a kernel module, because many mistakes have no visible effect. I ran both modules on a kernel that watches memory and locks, and then planted five faults in `gcap` to see whether this combination finds them. It does. Afterwards I repeated the measurements without a kernel build in the background.

### Prompt Context

**User prompt (verbatim):** see Step 1

**Assistant interpretation:** Bring the module to a state that a report can rely on.

**Inferred user intent:** Decide about Genode with numbers that hold.

**Commit (code):** together with this entry

### What I did

- `scripts/01-kernel.sh debug`: KASAN, lockdep, checks for sleeping in the wrong place, kmemleak.
- `scripts/09-plant-fault.py` and `FAULT=name` in `scripts/04-guest.sh`.
- `/dev/gcap` in `scripts/02-costs.c`, and `scripts/08-read-costs.py`.

### Why

A detector that has never reported anything could be switched off.

### What worked

Both modules pass on the debug kernel without a complaint and without a leak. Planted faults:

| Fault | Found by |
|---|---|
| The queue holds no reference | first test fails, kernel stops |
| Capabilities of a message are never given back | kmemleak |
| Memory is requested while a spinlock is held | `BUG: sleeping function called from invalid context` |
| Two answers get the same request | test "nobody can answer twice", then KASAN |
| Callers are never woken, as in my first version | the test does not end |

Quiet measurement, median of three rounds (`sources/runs/costs-with-gcap.log`):

| | one CPU | two CPUs | CPU kept busy |
|---|---|---|---|
| futex and shared memory | 1.59 µs | 5.63 µs | 1.61 µs |
| **gcap** | **1.75 µs** | **5.99 µs** | **1.74 µs** |
| caprpc | 1.82 µs | 5.71 µs | 1.86 µs |
| one kept pair of sockets | 2.14 µs | 6.53 µs | 2.23 µs |
| Genode, answer channel kept | 2.67 µs | 7.06 µs | 3.03 µs |
| Binder | 3.23 µs | 8.23 µs | 3.50 µs |
| Genode as it is | 4.85 µs | 10.09 µs | 5.26 µs |

These numbers replace those of Step 2, which were taken shortly after a kernel build.

### What didn't work

- `gcap` seemed to manage only 7,284 calls per second with one caller. The kernel build was running at the same time. On the quiet machine it is 101,456.
- With the fault `sleep` my test printed `GCAP_PASS`, since a program does not see the complaints of the kernel. `04-guest.sh` now reads the log and fails.
- My first search for complaints matched `you are not debugging` and `report a bug` in ordinary messages.

### What I learned

Keeping the answer channel would make a Genode call almost as fast without any module: 2.67 instead of 4.85 µs, and 7.06 instead of 10.09 µs. The module's own advantage is the number of open files. Time is a smaller second one.

### What was tricky to build

N/A

### What warrants a second pair of eyes

The kernel tests cannot show that a race never happens. `race()` runs 18 threads for 4 seconds.

### What should be done in the future

Use KCSAN, which looks for unprotected access to shared data. It needs a third kernel.

### Code review instructions

`scripts/04-guest.sh gcap debug` must end with `KERNEL has no complaints`, and `FAULT=twice NAME=fault-twice scripts/04-guest.sh gcap debug` must not.

### Technical details

Building the debug kernel took 12.5 minutes. A run of the tests on it takes about 40 seconds.

## Step 5: Corrections before the report

While I collected the code for the report, I read the module and my own numbers again. Two statements of Step 4 did not hold, and the module had a side effect on the load average. All three are corrected.

### Prompt Context

**User prompt (verbatim):** see Step 1

**Assistant interpretation:** The report must not rest on a single measurement or an explanation without evidence.

**Inferred user intent:** See Step 1.

**Commit (code):** together with this entry

### What I did

- Repeated the measurement three times (`sources/runs/costs-repeat-1.log` to `-3.log`).
- `do_call()` now waits with `TASK_KILLABLE | TASK_NOLOAD`. `07-gcap.c` checks the state of 50 waiting callers.

### Why

`genode-kept` was 3.98 µs in the first run and 2.67 µs in the second. I had drawn a conclusion from it.

### What worked

Medians of the four runs that include gcap:

| | one CPU | two CPUs |
|---|---|---|
| gcap | 1.75, 2.38, 2.60, 2.29 µs | 5.99, 9.02, 8.89, 7.42 µs |
| Genode, answer channel kept | 2.67, 3.69, 3.66, 3.69 µs | 7.06, 9.79, 9.98, 8.89 µs |
| Genode as it is | 4.85, 7.65, 7.45, 7.33 µs | 10.09, 15.39, 14.69, 15.20 µs |

The ratios are stable although the times are not. Compared with Genode as it is, gcap needs 31 to 36 % on one CPU and 49 to 61 % on two. Both kernels pass the tests of the changed module without a complaint.

### What didn't work

- Step 4 explains the higher numbers of Step 2 with a kernel build. I have no evidence for that. The value of `genode-kept` in Step 2 is an outlier of unknown cause, and the other rows differ by less than 10 % on one CPU, except for caprpc.
- Step 4 calls the kept answer channel almost as fast without any module, and does not mention its price. With one channel for each thread, a server that has received it can answer a later call to another server. With one for each server, the number of open files grows.
- The planted fault `reference` is also reported by KASAN, as `slab-use-after-free in do_call`. My output had shown only the first lines.

### What I learned

A killable sleep counts as load on Linux. In Genode nearly every component has a call to core open all the time, so the load average would have shown dozens on an idle system.

### What was tricky to build

N/A

### What warrants a second pair of eyes

`wait_event_state()` with a combined state is rare in the kernel. `__wake_up_sync_key()` with `TASK_NORMAL` reaches it because the state contains `TASK_UNINTERRUPTIBLE`.

### What should be done in the future

A waiting caller still cannot be frozen, so it would prevent a computer from going to sleep. This does not matter in a guest.

### Code review instructions

`python3 scripts/08-read-costs.py` with each of the logs. `git diff` of `do_call()`.

### Technical details

The laptop also ran other programs. The load average was 2.6 to 4.2 at the start and end of the three repetitions, and 3.9 around the first run.

## Step 6: Report and cleanup

The report is in the Obsidian vault, and the intermediate files of this ticket are removed. The user asked during this step to "remember to write vault reports at important milstones".

**Report:** `Research/2026/12/24/PROJECT REPORT - GENODE-069 - Capabilities and calls in a Linux kernel module - A Technical Deep Dive.md` in go-go-parc, commit e9a985f, pushed.

**Corrected while writing:** The comment in `scripts/patches/01-head-flag.patch` is right that bit 4 means something else in 6.18.71. It is `ENQUEUE_MIGRATING`. The stricter `verify.py` was applied to the log of the unchanged scheduler and rejects it: `Guest check failed: head: the preferred peer did not run next`.

**Removed:** object files and intermediate links of both kernels, all `run-*` directories, copies for patches. `sources/local` shrank from 8.7 to 2.8 GB. Free space on the disk rose from 141 to 146 GB.

**Kept in `sources/local`:** the Linux source with its archive (1.9 GB), both kernels with what is needed to build a module (0.9 GB), pahole. Step 1 of the plan needs them. After GENODE-069 they can go. Rebuilding both kernels takes about 25 minutes.

**Checked afterwards:** `04-guest.sh gcap plain` and `gcap debug` build the module and pass, without a complaint of the kernel. No guest and no tmux session of this ticket is running.

## Step 7: Corrections from GENODE-070

The work on the handover changed the module and showed two mistakes in what this ticket had concluded.

### Prompt Context

**User prompt (verbatim):** "can we do it by modifying the kernel so we can speed up the handover even more?" (the complete prompts are in the diary of GENODE-070)

**Assistant interpretation:** Improve the handover. The module stays in this ticket.

**Inferred user intent:** Fast calls for Genode on Linux.

**Commit (code):** e085926, d2be0ea

### What I did

- Any signal can now interrupt a call. The field `pending` of `struct gcap_call` allows the same thread to continue it.
- Accepted calls are kept in a hash table. The `xarray` allocated a node for each call.
- `scripts/02-costs.c` also counts how often the caller sleeps, and `scripts/04-guest.sh` can run on another computer (`ON=`).

### Why

Genode ends a thread by sending it a signal until it is gone. A thread that waited in a call could not be ended.

### What worked

N/A, see GENODE-070.

### What didn't work

Two statements from the steps above are wrong:

- "Callers wait killable" was described as sufficient. It makes `Thread::_deinit_native_thread()` wait forever.
- The high cost of two processors was described as something that no design of the messages can avoid. This was true for the benchmark only, because it tied the processes to processors. In addition, a large part of this cost comes from the virtual machine.

### What I learned

The numbers for two processors in this ticket are valid inside of a virtual machine only.

### What was tricky to build

N/A

### What warrants a second pair of eyes

N/A

### What should be done in the future

N/A

### Code review instructions

See GENODE-070, Steps 1 and 2.

### Technical details

N/A
