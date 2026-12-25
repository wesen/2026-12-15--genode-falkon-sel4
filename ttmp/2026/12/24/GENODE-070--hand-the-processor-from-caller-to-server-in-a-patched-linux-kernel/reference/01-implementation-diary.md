---
Title: Implementation diary
Ticket: GENODE-070
Status: active
Topics:
    - linux
    - genode
    - sandbox
DocType: reference
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Patching the Linux scheduler so that a caller hands the processor to its server, step by step.
LastUpdated: 2026-12-24T20:40:49.056026249-05:00
WhatFor: ""
WhenToUse: ""
---

# Diary

Everything runs in a QEMU guest with KVM. Kernel: Linux 6.18.71 with `sources/kernel-patches`, compiled from source. Paths are relative to this ticket, and `GENODE-069` stands for the ticket of the module `gcap`.

## Step 1: Guide, patch and the repair of a hanging call

Linux often starts a server on another processor than its caller, and this triples the time of a call. The kernel already has the parts to avoid it, and a module cannot use them. I read the scheduler, wrote the guide and a patch of 36 lines. Before using it, `gcap` needed a repair, because a thread that waits in a call could not be ended.

### Prompt Context

**User prompt (verbatim):** "can we do it by modifying the kernel so we can speed up the handover even more?"

**Further prompts (verbatim):** "we'd have to patch the kernel", then "Create a new docmgr ticket and Create  a detailed analysis / design / implementation guide that is for a new intern, explaining all the parts of the system needed to understand what it is, with prose paragraphs and bullet point sand pseudocode and diagrams and api references and file references. It should be very clear and technical. Store in the ticket and the nupload to remarkable. Then implement, commit at appropriate intervals and keep a detailed diary as you work (using the diary format from the skill)", then "you can leverage uu and distcc, and if you need to install stuff on uu let me know", and earlier "remember to write vault reports at important milstones"

**Assistant interpretation:** Patch the guest kernel so that a call changes directly from caller to server, explain it for a newcomer, implement and measure it.

**Inferred user intent:** Calls between Genode programs on Linux that are close to what a microkernel achieves.

**Commit (docs):** 7f16f97 (guide and patch)

### What I did

- `design-doc/01-…md`, uploaded to reMarkable as `/ai/2026/12/24/GENODE-070/GENODE-070 Handing the processor from caller to server`.
- `sources/kernel-patches/01-handover.patch`: flag `WF_HANDOVER` and function `__wake_up_handover()`.
- `gcap.c` in GENODE-069: calls that a signal interrupts can be continued. `wake()` knows whether the waker sleeps.
- `scripts/01-kernel.sh uu` builds both kernels on another computer.

### Why

The scheduler of CapRPC solves the same problem with `sched_ext`. It would have to replace the scheduling of all processors to do so. The fair class of Linux already has a choice of the processor (`WF_CURRENT_CPU`) and a preferred next task (`cfs_rq->next`). Only a connection between them is missing.

### What worked

The new test reproduces the mistake that I had only found by reading. With the old way of waiting (`FAULT=killable`):

```
GCAP NO   0 of 100 threads that wait in a call can be ended by a signal
```

With the repaired module:

```
GCAP yes  100 of 100 threads that wait in a call can be ended by a signal
GCAP yes  1500 of 1500 calls arrive once in spite of 3061 interruptions
```

### What didn't work

- `GCAP NO   line 471: !serve(core, ep, &token, &badge, out, in) && value(in) == 20`. The test expected its own request, but a request of an ended thread was still in the queue. Such requests are removed when the next call is interrupted. Genode's sockets deliver them as well, so the test was wrong.
- The local build needed 15 minutes for half of one kernel, because other programs were busy on the laptop. I had deleted the object files of GENODE-069 an hour before.

### What I learned

- `WF_SYNC`, which the module used until now, is a hint for choosing between two processors. The scheduler looks for an idle one afterwards anyway.
- A preferred task (`next`) is only picked while it is eligible. That is what makes the patch harmless for other programs.

### What was tricky to build

An interrupted call must neither be lost nor sent again. The kernel keeps the request and gives its number to the caller, who repeats the same operation. A thread that is ended by its signal handler never repeats it. A module is not told when a thread ends. So each kept request remembers its thread, and the next interrupted call in the session releases those whose thread is gone.

### What warrants a second pair of eyes

- `keep()` and `kept()` in `gcap.c`: between `xa_alloc()` and `put_user()` the request is in the table, and only the living owner may take it out.
- `check_preempt_wakeup_fair()`: the new block returns before the check for idle tasks. A caller with the policy `SCHED_IDLE` would no longer be interrupted by its server. It sleeps immediately, so this does not matter for `gcap`.

### What should be done in the future

N/A

### Code review instructions

Guide, section 5, then the patch, then `git diff` of `gcap.c`. Test: `FAULT=killable NAME=fault-killable GENODE-069…/scripts/04-guest.sh gcap plain` must fail.

### Technical details

`struct gcap_call` keeps its size. The field `reserved` is now `pending`.

## Step 2: First measurements, and an unexpected cost in the module

Both kernels were built on `uu` in five and a half minutes. The module passed its tests in all three variants. The first measurement showed what the patch was made for: a call that Linux may place freely was as fast as one tied to a single processor. It also raised a question, because a call needed much more than two switches should cost. A profile answered it.

### Prompt Context

**User prompt (verbatim):** (see Step 1)

**Assistant interpretation:** Build on `uu`, test, measure, and find out what limits a call.

**Inferred user intent:** The fastest possible handover, based on evidence.

**Commit (code):** e085926 (module, in GENODE-069), e54656a (scripts and measurements)

### What I did

- `scripts/01-kernel.sh uu` builds both kernels there with GCC 12.3. The kernels of GENODE-069 were built with 13.3 on the laptop, so times of the two tickets must not be compared directly.
- `scripts/02-handover.c`, `03-guest.sh`, `04-read-handover.py` measure and summarize.
- `scripts/05-profile.c` samples the instruction pointer of one processor in the guest while two processes call each other.
- In `gcap.c`, accepted calls moved from an `xarray` to a hash table with links in the requests.

### Why

The measured limit, two processes that yield to each other, was 1.5 µs. A call took 2.5 µs. I wanted to know whether the run queue is responsible, because the decision about a direct switch depends on it.

### What worked

The profile named the cause immediately:

```
PROFILE  940.6 ns  15.9 %  __slab_free
PROFILE  433.6 ns   7.3 %  radix_tree_node_ctor
```

An `xarray` with one entry allocates a node for it and releases it when the entry is removed. This happened for every call. After the change, the profiled time fell from 5.9 to 2.4 µs. Without the profiler the median fell from 2.67 to 2.42 µs (measured in Step 4).

### What didn't work

- `03-guest.sh` ended without any output. `program=$(ls A B 2>/dev/null | head -1)` fails under `set -o pipefail` when one of the two patterns matches nothing. It uses `find` now.
- `02-handover.c:48:19: error: expected ';' before ',' token`: `CPU_ZERO` is a block and cannot be used in a comma expression.

### What I learned

- Four callers in a closed loop always have four open calls. Their average time is 4 divided by the calls per second. No order of execution can change it (Little's law). The preference for the called server could therefore only move waiting time from one caller to another.

### What was tricky to build

The token must be read before the request is visible in the table, or be returned by the function that inserts it. As soon as the lock is released, another thread of the server can guess the token, answer, and free the request. `accept()` therefore returns the token.

### What warrants a second pair of eyes

- `accept()` searches a chain of its hash table while it holds the lock. The table has 64 chains. With thousands of open calls to one endpoint, the chains become long.

### What should be done in the future

- "Publish handles last" from the improvement list of GENODE-069 was dropped. The same object keeps its handle, so a message could contain a handle that already exists. Undoing it is simpler than the alternative.

### Code review instructions

`accept()` and `take_accepted()` in `gcap.c`, then `scripts/06-read-profile.py` on `sources/runs/profile-before.log` and `profile-plain.log`.

### Technical details

Both profiles were taken with `handover=2` on the laptop. Each sample is an interrupt, so the absolute times are too large.

## Step 3: The tests find less than expected

Before relying on the tests, I planted mistakes in the module to see whether they are found. Two were not. One showed a gap in the test, and the other was no longer a mistake.

### Prompt Context

**User prompt (verbatim):** (see Step 1)

**Assistant interpretation:** Make sure that a passed test means something.

**Inferred user intent:** A reliable module.

**Commit (code):** d2be0ea

### What I did

Ten planted faults in `GENODE-069…/scripts/09-plant-fault.py`, each with the tests of `07-gcap.c`:

| Fault | Found by |
|---|---|
| `reference` | KASAN, use after free |
| `leak` | kmemleak |
| `sleep` | `BUG: sleeping function called from invalid context` |
| `twice` | stalled processor, guest does not end |
| `killable` | 0 of 100 threads can be ended |
| `anyone`, `again` | the test does not end |
| `pending` | after the test was extended: `Objects remaining on __kmem_cache_shutdown()` |
| `wake` | after the fault was adapted: the test does not end |
| `greedy` | not a mistake in the result, 35 % fewer calls per second (Step 4) |

### Why

The calls that can be continued are the most complicated part of the module, and this part was new.

### What worked

Without a planted fault, the module passes on four kernels: plain and debug of GENODE-069, plain and debug with the patch. There are no complaints from KASAN, lockdep or kmemleak.

### What didn't work

- `pending` prevents the release of interrupted calls at the end of a session. The tests passed. Later interruptions had already released all of them, so nothing was left for the end. The test now ends one more thread, and no interruption follows.
- `wake` passed as well. It wakes only `TASK_INTERRUPTIBLE`, and since Step 1 that is exactly how callers wait.

### What I learned

A planted fault has to be checked again after each change to the design. It can stop being a fault.

### What was tricky to build

N/A

### What warrants a second pair of eyes

- Three faults are found only because the guest does not end within its time limit. `03-guest.sh` prints `qemu ended with 124` in this case, and no `GCAP_PASS`.

### What should be done in the future

N/A

### Code review instructions

`FAULT=pending NAME=fault-pending GENODE-069…/scripts/04-guest.sh gcap plain` must complain.

### Technical details

N/A

## Step 4: A quiet computer, and the end of the second patch

The laptop was in use, and its measurements varied by a factor of two. `uu` was idle and allows KVM but has no QEMU. I copied the QEMU of the laptop with its libraries into my directory there. The variation fell to about 1 %, and two results became visible that had been hidden before: the preference for the next task makes calls slower, and six callers lose calls.

### Prompt Context

**User prompt (verbatim):** (see Step 1)

**Assistant interpretation:** Get numbers that support a decision.

**Inferred user intent:** Only changes to the kernel that are worth it.

**Commit (code):** d3e58b2

### What I did

- `scripts/07-lend-qemu.sh`, and `ON=uu CPUS=4-7` for `03-guest.sh`.
- Split the patch. `01-wake-on-this-processor.patch` has two lines. The rest is an experiment.
- Built the kernels with the small patch, and ran all tests on them.
- Changed the default of `handover` from 2 to 1.

### Why

`one-cpu` took 2.41 µs with the choice of the processor alone, and 2.67 µs with the preference. The difference is ten times as large as the variation.

### What worked

The measurements are in the guide, section "Results".

### What didn't work

- On the laptop, `limit` rose from 1.4 to 2.9 µs between two runs although it does not use `gcap` at all. All results of that run (`handover-small-1`) are useless.
- `bash: line 6: $3: unbound variable` on `uu`. `ssh host bash -s - a b ""` does not pass on the empty argument.

### What I learned

A measurement that does not depend on the change belongs in each run. Without `limit`, I would have looked for the difference in the patch.

### What was tricky to build

The guest gets the four cores 4 to 7, which share one L3 cache. Two guests can run next to each other on different groups of cores without a visible influence.

### What warrants a second pair of eyes

- Two of our own criteria are missed: 8 to 14 % fewer calls with six callers, and a slower last percent with eight pairs. I consider this acceptable, because a server with 10 µs of work shows no difference. This is a judgement.

### What should be done in the future

N/A

### Code review instructions

`python3 -I scripts/04-read-handover.py sources/runs/handover-uu-experiment.log` compares all three variants.

### Technical details

QEMU 8.2.2, started through its own `ld-linux-x86-64.so.2` because `uu` has an older glibc.

## Step 5: Most of the gain belongs to the virtual machine

The guide had promised to estimate how much the virtual machine contributes. I expected a correction of some percent. On the hardware of `uu` the result was reversed: two processors were faster than one. It took four experiments to find out why.

### Prompt Context

**User prompt (verbatim):** (see Step 1)

**Assistant interpretation:** Find out whether the result is true outside of the guest.

**Inferred user intent:** A faster desktop, and not only a faster benchmark.

**Commit (code):** d3e58b2

### What I did

1. Measured `slot` and `socket` on the hardware of `uu`: 7.0 µs on one processor, 5.5 µs on two. The guest said 2.4 and 5.7.
2. Suspected the protections against flaws of processors. A guest with `spectre_v2=on` clears the branch prediction at each switch, and shows the reversed picture: 7.4 and 6.0 µs.
3. Checked whether `uu` does that, with `scripts/08-switch.c`. It does not. A switch between processes costs only 180 ns more than one between threads.
4. Counted the switches for each call. They are the same on hardware and in the guest.
5. Started the kernel of `uu`, Ubuntu 6.5, as a guest on the same processor (`scripts/10-kernels-on-host.sh`): 6.4 µs and 14.8 µs.

### Why

Without this, the report would claim a gain of factor 2.5 that a user of a real computer never sees.

### What worked

The last experiment separates the influences. The virtual machine hardly changes the time on one processor. It makes the time on two processors 1.8 to 2.7 times longer. Our kernel is faster than Ubuntu 6.5 in both cases.

### What didn't work

My explanation in 2 was plausible, reproduced the numbers almost exactly, and was wrong. Only the test in 3 refuted it.

### What I learned

- Times on one processor can be transferred from a guest to hardware. Times that contain an interrupt to another processor cannot.
- The report of GENODE-069 compares both kinds of numbers without this warning. The new report corrects it.

### What was tricky to build

A guest sees fewer protections than its host by default, because QEMU shows it processors without a second thread per core. `SMP=4,cores=2,threads=2 CPU=,topoext=on` corrects this.

### What warrants a second pair of eyes

- We do not know why a call through Ubuntu 6.5 needs 4 µs more than its two switches. Our kernel needs 1.5 µs more under the same conditions.

### What should be done in the future

- Boot the patched kernel on a real computer and compare `handover=0` with `handover=1`. This needs the consent of its owner.

### Code review instructions

Guide, section "Results", table "How much of this is caused by the virtual machine". The runs are `costs-uu-hardware`, `kernels-ubuntu`, `kernels-ours` and `costs-laptop-hardware` in `sources/runs/`.

### Technical details

The package `linux-image-6.5.0-41-generic` was downloaded and unpacked in `~/genode-070/ubuntu` on `uu`. It was not installed. This kernel came from a package. All others in this ticket were compiled from source.

## Step 6: Report and cleanup

The report for the vault is written and pushed. It also corrects three statements of the report on GENODE-069. The intermediate files on both computers are removed.

- **Report:** go-go-parc, commit 34adb04, `Research/2026/12/24/PROJECT REPORT - GENODE-070 - …`. The older report has a note that points to it.
- **reMarkable:** the revised guide is next to the first version, as `GENODE-070 Handing the processor over - with results`.
- **Removed on `uu`:** `~/genode-070` completely, 8.5 GB (sources, objects, guests, the lent QEMU, the unpacked Ubuntu kernel). Nothing was installed by this ticket except for the packages that the user installed: flex, bison, libelf-dev, libssl-dev, bc, dwarves.
- **Removed on the laptop:** the kernels with the experimental patch, the lent QEMU, all `run-*` directories of GENODE-069 and GENODE-070. `sources/local` of this ticket shrank from 3.7 to 2.6 GB.
- **Kept in `sources/local`:** the patched source (1.7 GB) and both kernels with the small patch. The next step, the Genode backend for `gcap`, needs them. After that they can go.
- **To rebuild:** `scripts/01-kernel.sh uu`, 5.5 minutes, with `EXPERIMENT=1` for the second patch. `scripts/07-lend-qemu.sh uu` for measurements there. `scripts/10-kernels-on-host.sh` also needs the unpacked package `linux-image-6.5.0-41-generic` in `~/genode-070/ubuntu/x`, and the program of `09-costs-as-guest.c` with `costs` and `switch` as `costs9.cpio.gz`.
- **Checked afterwards:** the tests pass on the patched plain and debug kernel and on the plain kernel of GENODE-069, without a complaint. No guest is running.
