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
