---
Title: Handing the processor from caller to server
Ticket: GENODE-070
Status: active
Topics:
    - linux
    - genode
    - sandbox
DocType: design-doc
Intent: long-term
Owners: []
RelatedFiles: []
ExternalSources: []
Summary: Guide for newcomers. How a call between two processes passes through the Linux scheduler, a patch of 36 lines that hands the processor over directly, its use in gcap, tests and limits.
LastUpdated: 2026-12-24T20:40:48.72261519-05:00
WhatFor: ""
WhenToUse: ""
---

# Handing the processor from caller to server

*Analysis, design and implementation guide. Written for somebody who joins the project and knows C and the basic idea of a process. No knowledge of Genode, of our kernel module or of the Linux scheduler is assumed.*

## 1. What this is about

Genode is an operating system made of many small programs. They share no memory by default and work together by calling each other. When a user ticks off a task, the program *Tasks* sends a request to the program *Store*, waits, and continues when the answer arrives. Such a **call** always has the same shape:

```
Tasks (caller)                            Store (server)
                                          waits for a request
sends "mark 12 as done"  ------------->   wakes up
waits                                     does the work
wakes up                 <-------------   answers "ok", waits again
```

At any moment only one of the two has something to do. The caller sleeps while the server works, and the server sleeps until the next request. So one processor is enough for both, and nothing would be lost if it changed directly from one to the other.

Linux does not know this. It sees one task that wakes up another, and a moment later one that goes to sleep. It may start the server on a different processor, or let an unrelated program run first. Both are reasonable for independent programs. For a call they cost time:

| 4 bytes to another process and 4 bytes back, through our module | Time |
|---|---|
| Both on one processor | 1.8 µs |
| On two processors | 6.0 µs |

This ticket teaches the kernel the missing fact. A small patch adds one function, `__wake_up_handover()`. It means: *wake this task, and let it run here in my place, because I am going to sleep now*. Our kernel module `gcap` calls it for each request and each answer.

After reading this guide you should be able to explain

- what happens in the kernel between a request and its answer,
- why it takes the time it takes, and which part of it can be avoided,
- what the patch changes, and why it cannot be used to get more processor time than others,
- how to build, test and measure it.

> **Status.** The measurements in sections 1 and 4 come from GENODE-069. The patch and the changes to `gcap` are proposals in this document. The section "Results" at the end is filled in after the implementation.

## 2. Where this belongs

Genode can use Linux as its kernel. Each Genode program is then a Linux process, and the calls between programs have to be built from what Linux offers. Today these are Unix sockets, which need so many open files that a desktop ended at its sixth application (GENODE-065). In GENODE-069 we wrote a kernel module that replaces them.

```
+-----------------+   +-----------------+   +------------------+
|  Tasks          |   |  Store          |   |  other programs  |     processes
+--------+--------+   +--------+--------+   +---------+--------+
         | ioctl(CALL)         | ioctl(SERVE)         |
=========|=====================|======================|============ system call
+--------v---------------------v--------+             |
|  gcap.ko                              |             |             our module
|  tables of capabilities, queues,      |             |
|  messages, open calls                 |             |
+-------------------+-------------------+             |
                    | wake up, sleep                  |
+-------------------v---------------------------------v--------+
|  wait queues            kernel/sched/wait.c                  |    Linux
|  scheduler core         kernel/sched/core.c                  |    (this ticket
|  fair scheduling class  kernel/sched/fair.c                  |     changes it)
+-------------------------------+------------------------------+
                                |
                 CPU 0    CPU 1    CPU 2    CPU 3
```

Everything runs in a virtual machine, QEMU with KVM. A mistake in the kernel cannot damage the computer you work on. **Never load the module or boot this kernel on the laptop itself.**

### 2.1 The module in five minutes

You need these terms of `gcap`. The interface is in `gcap.h`, the module in `gcap.c`, both in `GENODE-069…/sources/gcap/`.

- A **session** is one open file of `/dev/gcap`. Usually each process has one. It owns a table.
- A **handle** is a number in this table. It stands for an **object** of some program and is the permission to call it. This combination is called a **capability**. A number that is not in the table is refused, so nobody can invent a permission.
- An **endpoint** belongs to a server. It has a queue of requests that have not been accepted yet. Each object belongs to one endpoint.
- A **request** is one call, from the moment it is sent until its answer is collected. It contains the message.
- A **token** is the number under which a server has accepted a request. The server uses it to answer. Several accepted requests can be open at once.

Two operations matter here:

| Operation | Used by | Meaning |
|---|---|---|
| `GCAP_CALL` | caller | send a request to a handle, sleep, return with the answer |
| `GCAP_SERVE` | server | answer an accepted request, then sleep until the next one arrives, and return with it |

`GCAP_SERVE` does two things in one system call because servers do them alternately all the time. A complete call therefore needs two system calls: one `CALL` and one `SERVE`.

## 3. How Linux lets a task sleep and wakes it up

A **task** is what Linux schedules: a thread, or a process that has only one. This section follows one call through the kernel. The paths are relative to the kernel source, version 6.18.71 with our patch.

### 3.1 Sleeping

A task that waits puts itself into a **wait queue** and marks itself as not runnable. Then it calls the scheduler, which picks somebody else. The macro `wait_event_interruptible(queue, condition)` contains this loop (`include/linux/wait.h:304`):

```
loop:
    enter the wait queue, set my state to INTERRUPTIBLE
    if condition: leave the loop
    if a signal has arrived: return -ERESTARTSYS
    schedule()                    # other tasks run here
leave the wait queue, set my state to RUNNING
```

The order is important. The state is set *before* the condition is checked. If somebody makes the condition true and wakes the task between the check and `schedule()`, the state is RUNNING again and `schedule()` does not put the task to sleep. No wake-up is lost.

The state also determines what can end the sleep:

| State | Woken by |
|---|---|
| `TASK_INTERRUPTIBLE` | the condition, or any signal that has a handler |
| `TASK_KILLABLE` | the condition, or a signal that ends the process |

### 3.2 Waking

`wake_up()` and its relatives take the tasks from a wait queue and call `try_to_wake_up()` for them (`kernel/sched/core.c:4165`). This function makes three decisions that matter to us:

```
try_to_wake_up(p):
    1. is p really asleep?                     otherwise there is nothing to do
    2. cpu = select_task_rq(p)                 on which processor shall it run?
    3. put p into the run queue of cpu         enqueue_task()
    4. wakeup_preempt(p)                       shall it interrupt who runs there?
```

Each processor has its own **run queue**, the set of tasks that want to run there. Decision 2 selects one of them. If it is the queue of another processor, and that processor is idle, it has to be woken with an interrupt. This is where the two-processor case loses its time.

### 3.3 Choosing the next task

When a task sleeps or has used up its time, `__schedule()` (`kernel/sched/core.c:6822`) asks for the next one. Normal programs belong to the **fair class** in `kernel/sched/fair.c`. Its algorithm is called EEVDF. You need four of its ideas:

- **Virtual runtime.** Each task has a counter that grows while it runs. With equal priorities it grows equally fast for all of them.
- **Lag.** This is the difference between what a task should have received up to now and what it has received. Somebody who got less than others has a positive lag.
- **Eligible.** A task is eligible if its lag is not negative (`entity_eligible()`, `fair.c:818`). Only eligible tasks are picked. This rule keeps the distribution fair.
- **Deadline.** Among the eligible tasks, the one with the earliest virtual deadline runs. Usually it then runs for a **slice**, which is 2.1 ms in our virtual machine with four processors.

There is one exception to the last rule, and it is the one we need. Each run queue has a field `next`, called the **next buddy**. If it is set and eligible, it is picked regardless of deadlines (`pick_eevdf()`, `fair.c:1025`):

```c
/* Picking the ->next buddy will affect latency but not fairness. */
if (sched_feat(PICK_BUDDY) &&
    cfs_rq->next && entity_eligible(cfs_rq, cfs_rq->next))
        return cfs_rq->next;
```

An ordinary wake-up does not set this field, since the feature `NEXT_BUDDY` is off by default (`kernel/sched/features.h:32`).

### 3.4 The complete call

This is a call with both tasks on CPU 0 and nobody else there:

```
time   CPU 0                                                       state
 |     Tasks:  CALL enters the kernel, copies the message in       Tasks runs
 |             queues the request
 |             wake up Store:   Store -> run queue of CPU 0        both runnable
 |             sleep:           Tasks leaves the run queue
 |     ------- switch to Store -------
 |     Store:  finds the request, copies the message out           Store runs
 |             SERVE returns to user space
 |             ... does the work ...
 |             SERVE enters the kernel, copies the answer in
 |             wake up Tasks:   Tasks -> run queue of CPU 0        both runnable
 |             sleep:           Store leaves the run queue
 |     ------- switch to Tasks -------
 v     Tasks:  copies the answer out, CALL returns                 Tasks runs
```

A call needs two switches from one process to another. No design with separate processes can avoid them.

## 4. The two ways in which the processor gets lost

### 4.1 The other processor

In the diagram above, `select_task_rq()` chose CPU 0. Often it does not. The function for the fair class (`select_task_rq_fair()`, `fair.c:8739`) looks for an idle processor that shares a cache with the present one. On a desktop there nearly always is one. This is a good choice for independent tasks: they can run at the same time.

A caller and its server never run at the same time. The result is this:

```
CPU 0   Tasks: request, wake up Store |  idle  .  .  .  .  .  .  .  .  | Tasks continues
                                    \                                  /
CPU 2   idle (sleeping deeply)       interrupt, wake up | Store | interrupt
```

Each call now contains two interrupts to a sleeping processor. In our measurement, 1.8 µs became 6.0 µs.

`wake_up_sync()`, which `gcap` uses today, tells the scheduler that the waker is about to sleep. The scheduler takes this as a hint for the comparison of two processors (`wake_affine()`), and then still looks for an idle one.

### 4.2 The other task

Suppose that a third program calculates on CPU 0. After Tasks has gone to sleep, two tasks are runnable there: Store and the calculating program. EEVDF usually prefers Store, because it has slept and has an early deadline. But this is not certain. If Store has used more than its share recently, or if the other task has an earlier deadline, Store waits for up to a slice.

The typical call is not affected, and the slowest calls are. For a desktop these matter, since the delay of a key press is the sum of several calls.

## 5. The design

The kernel gets one new function:

```c
void __wake_up_handover(struct wait_queue_head *wq_head, unsigned int mode);
```

It wakes one task from the queue and changes the two decisions of section 4 for it:

| Decision | Ordinary wake-up | `__wake_up_handover()` |
|---|---|---|
| Which processor? | an idle one, if possible | the one of the waker, if the task may run there |
| Interrupt the waker? | if the woken task is due | no, the waker sleeps at once |
| Who is next here? | the eligible task with the earliest deadline | the woken task, if it is eligible |

The function makes a demand in return: **the waker must sleep immediately afterwards.** If it continues to work, the woken task waits for it although another processor may be idle.

### 5.1 The patch

The patch is `sources/kernel-patches/01-handover.patch`, 36 lines in five files.

**A new flag.** `try_to_wake_up()` passes a set of flags through all decisions. We add one (`kernel/sched/sched.h:2391`):

```c
#define WF_SYNC         0x10  /* Waker goes to sleep after wakeup */          exists
#define WF_CURRENT_CPU  0x40  /* Prefer to move the wakee to the current CPU */  exists
#define WF_HANDOVER     0x100 /* Waker sleeps at once, run the wakee in its place */  new
```

**Choice of the processor.** Nothing has to be written. `WF_CURRENT_CPU` exists since a similar problem was solved for `seccomp`, where one process supervises the system calls of another (`kernel/seccomp.c:1188`).

**Choice of the next task.** `check_preempt_wakeup_fair()` (`fair.c:8976`) is called after a task was put into a run queue and decides whether it interrupts the running one. We leave early:

```c
if (wake_flags & WF_HANDOVER) {
        if (!pse->sched_delayed)
                set_next_buddy(pse);
        return;                 /* do not interrupt the waker */
}
```

`set_next_buddy()` sets the field `next` on all levels of the hierarchy of control groups. The next call of `pick_eevdf()` finds it.

**The function itself** combines the three flags and is exported, so that a module may call it (`kernel/sched/wait.c:170`). `EXPORT_SYMBOL_GPL` restricts this to modules under the GPL, which `gcap` is.

### 5.2 Why nobody gets more than their share

It would be a serious fault if two programs could keep a processor by calling each other. The patch does not permit that, for two reasons:

1. `pick_eevdf()` follows `next` only if this task is **eligible**. A server that has used more than its share is not. Then the ordinary rules apply, and the other program runs.
2. The virtual runtime is counted as before. Nothing is given away.

The handover thus changes *who is next* and not *how much each one gets*. A test verifies this with a program that calculates on the same processor. Its share must be the same with and without the handover.

The consequence is that a server can still be delayed when it has used up its share. Section 6 discusses what would be necessary to avoid that too.

### 5.3 When gcap may use it

The demand from section 5 has to be fulfilled in each place where `gcap` wakes somebody:

| Situation | Does the waker sleep immediately? | Wake-up |
|---|---|---|
| `CALL`: a request was queued | yes, the caller waits for the answer | handover |
| `SERVE`: answer and wait, queue is empty | yes | handover |
| `SERVE`: answer and wait, queue is not empty | no, it takes the next request | ordinary |
| `SERVE`: only answer | no, it returns to user space | ordinary |
| an object is withdrawn, a server ends | no | ordinary |

The third row is important for busy servers. Suppose that six programs call the same server. After the answer to the first one, the server has more work. If it pulled the first caller to its own processor, that caller would wait until the server has finished everything.

In pseudocode:

```
do_call(session, handle, message):
    r = new request with the message
    lock endpoint;  append r to the queue;  unlock
    wake one server with HANDOVER
    sleep until r is DONE
    copy the answer to the caller

do_serve(session, token, answer, wait):
    if token:
        r = remove token from the table of accepted requests
        copy the answer into r
        lock endpoint
        r.state = DONE
        if wait and the queue is empty:  wake the caller with HANDOVER
        else:                            wake the caller normally
        unlock
    if not wait: return
    sleep until the queue contains a request;  take it
    copy it to the server together with badge and token
```

The parameter `/sys/module/gcap/parameters/handover` selects the behaviour while the system is running, so that all variants can be compared in the same boot:

| Value | Wake-up |
|---|---|
| 0 | `__wake_up_sync_key()`, as before this ticket |
| 1 | `__wake_up_on_current_cpu()`: choice of the processor only |
| 2 | `__wake_up_handover()`: processor and next task. This is the default |

`gcap` can still be compiled for a kernel without the patch. It then always behaves as with value 0.

### 5.4 A repair that has to come first

The review of `gcap` found a mistake in the place that we are going to change. A caller sleeps in the state `TASK_KILLABLE`. Only a signal that ends the whole process can interrupt it. Genode ends a single thread differently (`repos/base-linux/src/lib/base/thread_linux.cc:109`):

```
Thread::_deinit_native_thread():
    repeat:
        send signal 32 to the thread          # its handler calls exit()
        until the thread does not exist any more
```

If this thread waits in a `CALL`, the handler never runs, and the loop never ends.

The sleep therefore has to be interruptible by every signal. This raises a new question: what happens to the call? The request has been sent, and perhaps the server is working on it. Sending it again would execute it twice. The answer is that an interrupted call **remains open and can be continued**:

```
struct gcap_call { u32 handle;  u32 pending;  struct gcap_message out, in; };

first ioctl:   pending = 0          a new call
               signal arrives  ->   the kernel keeps the request, writes its number to
                                    pending and returns EINTR. The handler runs.
second ioctl:  pending = number     the kernel finds the request and waits again.
                                    Nothing is sent a second time.
```

For the caller, the usual loop is sufficient:

```c
while (ioctl(fd, GCAP_CALL, &call) == -1 && errno == EINTR)
        ;       /* call.pending was set by the kernel */
```

Three cases need care:

- **The thread never comes back**, because its handler ended it. The request then belongs to nobody. Each kept request stores which thread it belongs to. Whenever another call is interrupted, and when the session is closed, requests of threads that no longer exist are released.
- **Another thread uses the number.** This is refused with `ESRCH`. Only the thread that made the call can continue it.
- **The process is being killed.** There will be no second `ioctl`, so the request is released immediately.

## 6. Alternatives

**A scheduler of our own through `sched_ext`.** Linux can load a scheduler as a verified program at run time. CapRPC, one of our sources, contains one that prefers the called process. It needs no patch. But it takes over the scheduling of all tasks it is responsible for, and would have to solve everything that the fair class already does: several processors, idle processors, control groups, priorities. The scheduler of CapRPC works on one processor. In addition, the module would have to report each call to it. *Decision: no. Two existing mechanisms of the fair class are sufficient.*

**Export `__wake_up_on_current_cpu()` only.** This would be a patch of one line. It solves section 4.1 and not 4.2. *Decision: it remains as variant 1, so that we can measure what the rest contributes.*

**Switch directly, without the run queue.** The module could put the caller to sleep and start the server in one step. The run queue would be skipped completely. This is what small kernels such as seL4 do. In Linux, one step would have to replace about ten functions that also keep statistics, control groups and tracing correct. *Decision: not now. First we measure how much of the 1.8 µs is caused by the run queue. If it is a large part, this will be the next ticket.*

**Let the server use the time of the caller.** Then a server could not be delayed because it has used up its share, and a server that works for many could not be blamed for it. Linux has a beginning of this for locks, called proxy execution (`find_proxy_task()`, `core.c:6670`). In 6.18 it gives up when the tasks are on different processors, and it cannot be combined with `sched_ext`. *Decision: not now. It is the right idea for the remaining slow calls, and it changes much more.*

**Do not sleep at all.** The server could watch shared memory in a loop. This is fastest and occupies a processor completely. With 40 programs this is impossible. *Decision: no.*

## 7. What can go wrong

| Risk | Consequence | Countermeasure |
|---|---|---|
| The waker does not sleep | The woken task waits although processors are idle | Table in section 5.3, review of each use |
| Two programs keep a processor | Others starve | `entity_eligible()`, test of the share |
| One busy server and many callers | Callers pile up on one processor | Ordinary wake-up if the queue is not empty, measurement with six callers |
| A server is pulled from processor to processor | It loses the contents of its caches | Measurement with several callers. Work of realistic length shows whether it matters |
| The woken task is still marked as delayed | The scheduler warns about it | Check of `sched_delayed`, debug kernel |
| The patch does not fit a new kernel | It has to be adapted | 36 lines, one version is pinned |

One more fact about the numbers: in a virtual machine, an interrupt to another processor is more expensive than on real hardware, because the host is involved. The gain in the two-processor case will therefore look larger here than it would be on the laptop. The ticket measures the mechanisms that need no module on the laptop too, to estimate the difference.

## 8. Tests and measurements

**Correctness.** `GENODE-069…/scripts/07-gcap.c` is extended:

- a thread that waits in a call is ended with a signal, as Genode does it. This must fail with the old module.
- a call is interrupted 1,000 times and continued. The server must see each request exactly once.
- a foreign thread tries to continue a call and is refused.
- threads that end while waiting leave nothing behind (kmemleak).

All tests run with all three values of `handover`, on the plain and on the debug kernel. The debug kernel checks memory (KASAN) and locks (lockdep).

**Speed and fairness.** `scripts/02-handover.c` is new. In contrast to the earlier benchmark, it does not tie processes to processors, because the choice of the processor is what we want to observe. It measures

| Situation | Question |
|---|---|
| One caller, one server, nothing else | Does a free placement reach the time of one processor? |
| The same with a calculating program on each processor | What happens to the slowest calls, and does the share of the calculating programs change? |
| Six callers, one server | Is anything lost with a busy server? |
| Server that works for 50 µs | Does it matter in practice? |
| `sched_yield()` between two processes | What are two system calls and two switches worth, the lower limit? |

Median, 99 %, 99.9 % and the slowest call are reported. The variants alternate within one boot, so that changes on the host affect all of them.

**The design has succeeded if**

1. a call without other load takes at most 1.3 times the time on one processor,
2. with load on all processors, no reported value is worse than before beyond its variation,
3. the share of the calculating programs changes by less than 5 percentage points,
4. six callers and one server lose less than 5 % of their calls per second,
5. the debug kernel has no complaint.

If a criterion is missed, this is a result and is reported as such.

## 9. Implementation, step by step

1. **Kernel.** Write the patch. `scripts/01-kernel.sh plain` and `debug` create a copy of the source of GENODE-069 with hard links, apply the patch and build. This takes about 12 minutes for each.
2. **Repair.** Write the test with the ended thread and see it fail. Then change `do_call()` in `gcap.c` as described in section 5.4.
3. **Handover.** Replace `wake()` in `gcap.c` by a function that knows whether the waker sleeps. Adapt `do_call()`, `finish()` and `do_serve()` according to section 5.3.
4. **Tests** on both kernels with all variants, including planted faults: a missing check for the queue, and a request that is not released.
5. **Measure**, compare with section 8, and fill in the results.
6. **Decide** about the direct switch, based on the lower limit.

### Your first hour

```sh
cd ttmp/2026/12/24/GENODE-070--…
scripts/01-kernel.sh plain                  # once
scripts/03-guest.sh gcap plain              # tests of the module, some seconds
scripts/03-guest.sh handover plain          # measurements, about a minute
less sources/runs/handover-plain.log
```

Then read in this order:

1. `GENODE-069…/sources/gcap/gcap.h` completely.
2. In `gcap.c`: `do_call()`, `next_request()`, `do_serve()`, `finish()`.
3. The patch, with `check_preempt_wakeup_fair()` and `pick_eevdf()` next to it.
4. `needs()` in `07-gcap.c`, as an example of how the interface is used.

Two exercises to check your understanding:

- Remove `return` from the new block in `check_preempt_wakeup_fair()`. Which additional switch can now happen, and between which two tasks?
- A server answers one request and finds another one in its queue. Draw the timeline for two processors, once with the ordinary wake-up and once with a handover.

### If something does not work

| Symptom | Usual reason |
|---|---|
| `modpost: "__wake_up_handover" undefined` | The module was compiled against the patched headers and an unpatched kernel |
| All variants have the same times | The parameter was not changed, or the processes are tied to processors |
| The guest ends without a message | `sources/runs/*.log` contains the output of the kernel. Look for the first `BUG` |
| Times vary by a factor of two | Something else is running on the laptop. Compare the variants of one boot only |

## 10. Reference

### Kernel functions

| Function | Place | Meaning here |
|---|---|---|
| `__wake_up_handover(q, mode)` | `kernel/sched/wait.c:170` | **new.** Wake one task and prefer it here. The caller sleeps at once |
| `__wake_up_on_current_cpu(q, mode, key)` | `kernel/sched/wait.c` | exists, now exported. Choice of the processor only |
| `__wake_up_sync_key(q, mode, key)` | `kernel/sched/wait.c:208` | exists. A hint without a guarantee |
| `wait_event_interruptible(q, condition)` | `include/linux/wait.h` | Sleep until the condition is true or a signal arrives |
| `try_to_wake_up(p, state, flags)` | `kernel/sched/core.c:4165` | Processor, run queue, interruption |
| `select_task_rq_fair(p, cpu, flags)` | `kernel/sched/fair.c:8739` | Choice of the processor. Obeys `WF_CURRENT_CPU` |
| `check_preempt_wakeup_fair(rq, p, flags)` | `kernel/sched/fair.c:8976` | Place of the new block |
| `set_next_buddy(se)` | `kernel/sched/fair.c:8897` | Prefer this task at the next choice |
| `pick_eevdf(cfs_rq, protect)` | `kernel/sched/fair.c:1025` | Choice of the next task |
| `entity_eligible(cfs_rq, se)` | `kernel/sched/fair.c:818` | Has this task received at most its share? |

### Operations of gcap that change

| Operation | Change |
|---|---|
| `GCAP_CALL` | The field `reserved` becomes `pending`. `EINTR`: a signal arrived, repeat the same call to continue it. `ESRCH`: `pending` is unknown or belongs to another thread |
| `GCAP_SERVE` | None in the interface. It hands over if it answers, waits, and the queue is empty |
| parameter `handover` | 0, 1 or 2, see section 5.3 |

### Files

| File | Content |
|---|---|
| `sources/kernel-patches/01-handover.patch` | The change to Linux |
| `scripts/01-kernel.sh` | Builds the patched kernels |
| `scripts/02-handover.c` | Measurement of speed and fairness |
| `scripts/03-guest.sh` | Starts a virtual machine with this kernel |
| `reference/01-implementation-diary.md` | What was done, what failed, and why |
| `GENODE-069…/sources/gcap/` | The module. It stays there, and is developed further there |
| `GENODE-069…/scripts/07-gcap.c` | Its tests |

### Terms

| Term | Meaning |
|---|---|
| Handover | The processor changes directly from a waker to the task it woke |
| Run queue | The tasks that want to run on one processor |
| Wait queue | The tasks that wait for one event |
| Next buddy | The task that a run queue prefers at the next choice |
| Eligible | A task that has received at most its share |
| Slice | The time a task runs before another choice is made |
| Endpoint | The place where a server receives requests |

### Further reading

- `Documentation/scheduler/sched-eevdf.rst` in the kernel source
- The guide *Fast local RPC on Linux*, `GENODE-069…/sources/linux-rpc-guide.md`, sections "Follow one call across the CPU" and "Prefer a peer without starving others"
- Design of `gcap`: `GENODE-069…/design-doc/01-capabilities-and-calls-between-linux-processes.md`

## Results

*To be filled in after the implementation.*
