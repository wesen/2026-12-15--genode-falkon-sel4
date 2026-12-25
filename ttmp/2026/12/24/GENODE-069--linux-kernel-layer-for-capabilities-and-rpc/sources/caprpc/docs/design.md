# How the prototype works

## From four bytes to a nested transaction

The launcher creates all channels, allocates shared state and forks a single-threaded process for each role. It pins the workers to one logical CPU. Role 0 is the client, 1 through D are servers, and role 9 is an optional busy probe. Each edge is bidirectional. At most one call is outstanding. A sends integer i. Each server optionally burns thread CPU time and asks the next server to process i. Each adds one as it returns. The expected answer is i + D.

Three transport choices share these semantics.

* `packet` uses a connected Unix `SOCK_SEQPACKET` pair per edge, checks record size, closes the unused ends after fork, retries interruptions and suppresses SIGPIPE.
* `slot` uses a shared anonymous mapping and a lock-free 32-bit turn word. A release store publishes the new word before `FUTEX_WAKE`. The receiver loops on an acquire load and sleeps with `FUTEX_WAIT` only while the old value matches. A changed value yields `EAGAIN`. Every wake rechecks ownership. Only one peer can publish before the other hands the slot back.
* `device` uses a blocking kernel call, then retrieves the cached response locally. [The module](device.md) checks a local handle and resolves a trusted badge. The same cooperative budget metadata travels separately.

The timing control `fair` omits the ledger. `tracked` runs it under ordinary Linux scheduling, so you can measure the cost of bookkeeping independently of any BPF policy.

## A single owner

The C context in [context.c](../src/context.c) has a root budget, a stack of up to eight frames and one outstanding offer. It starts held by role 0. Ownership changes as follows.

1. The sender closes its CPU interval, charges the shared root, validates the next role or the top reply frame, and becomes unable to spend. It writes a fresh ticket into the target’s hint with release ordering. The root is in transit and has no holder.
2. The transport publishes the request or reply. The kernel may make the target runnable. A scheduler preference is possible here. The preference alone never transfers application ownership.
3. After receiving the payload, the target acquire-loads the ticket. It checks call number, direction, target, deadline and transfer ordinal. For depth D and call k, request to role j uses ticket `2D(k−1)+j`. Return to j uses `2D(k−1)+2D−j`. No stale generation can become the next valid transfer.
4. Acceptance pushes a frame on a request or pops the matching frame on a reply. Only the receiver can now charge work. It clears the transient hint. The next independent call retains the root’s balance through the rest of its period.

For A → B → C, the four tickets of the first call are 1, 2, 3, 4. If A spent 100 µs, B spent 150 µs and C spent 200 µs, the original 1,000 µs has 550 µs left for B’s continuation. The stack holds identities. No frame contains a second allowance.

This protocol relies on exclusive synchronous ownership. The sender relinquishes credit **before** the actual blocking syscall. The recipient can safely accept if the sender gets preempted before sleeping. That is a cooperative substitute for requiring proof of a kernel wait. It does not authenticate a dependency between arbitrary tasks. A caller cannot unilaterally reclaim a live offer. Multicore, fan-out and mutually untrusting servers would require additional synchronization and authorization.

## Accounting boundaries

`CLOCK_THREAD_CPUTIME_ID` measures the CPU work in each holder interval. The client starts before beginning a request. A receiver starts after transport receive and ticket validation. The interval ends just before publishing a transfer or after final validation. Blocking, transport syscalls outside the interval, and some timestamp and handoff overhead are excluded. Whole-worker CPU measurements are also reported. They answer a broader question.

The period is defined by `CLOCK_MONOTONIC` starting at the launch barrier. A window with no work earns no carryover. On an interval crossing a boundary, the measured CPU time is partitioned in proportion to wall overlap. The exact CPU total is conserved, with integer remainder assigned to the last part. Attribution across windows is approximate if the holder was preempted. The code handles whole middle windows in constant time. `overrun_ns` retains spending above the quota. `remaining_ns` saturates at zero.

BPF’s `running` and `stopping` sample elapsed selected time independently. These observations may include interrupt time or virtual CPU delays. The service ledger does not debit that same work twice. It also does not claim that Linux enforces the root’s budget. A slice request can expire while a method is executing. The root is reconciled on the next explicit ownership boundary.

## The sched_ext path

[The loader](../src/loader.c) opens the object, checks the map layout, loads it and maps an array with `BPF_F_MMAPABLE`. The children inherit this mapping. The parent registers child TIDs in a separate hash map and attaches `rpc_ops` after forking so the workers never inherit its link. Workers enter `SCHED_EXT` behind a barrier. The parent waits for every worker before starting the trial. It retains child identities with `waitid(WNOWAIT)` until the link is detached, preventing reuse while registered. BPF records each running task’s birth timestamp as an additional check.

[The policy](../bpf/caprpc.bpf.c) sets `SCX_OPS_SWITCH_PARTIAL`, returns the previous CPU in selection, and inserts from enqueue only. It uses a local FIFO. A matching wake may receive `SCX_ENQ_HEAD`. There is no forced preemption or bypass of Linux’s context switch. Queue flags requested by the core are preserved.

A ticket is considered once per target. Invalid generations or expired hints cannot add a boost. The cooperative publication is visible for at most 100 ms or the deadline, whichever comes first. An already-runnable receiver may accept a perfectly valid RPC without ever being enqueued.

* With a probe, a single pool of four head insertions is replenished when the probe runs. No competitor means the burst limit is inactive.
* Shadow records whether the offer was depleted while still allowing a bounded head insertion. Donate additionally requires positive remaining time in the same window. Its requested slice is the minimum of configured slice, remaining root credit and time to the end of that window.
* An ordinary enqueue still supplies a working slice. A root with zero quota can finish a call and wake its client. Fair service and kernel scheduling classes remain under Linux control.

The supervisor checks for early exits and per-call and overall deadlines. If a peer dies or stalls it terminates the group, detaches, reaps all peers and invalidates the outstanding chain. A failed run never produces latency JSON. Fresh runs use fresh mappings. This is fail-stop recovery for a benchmark, not a durable retry protocol. The explicit detach test stops the scheduler between warmup and measured calls without breaking IPC.

## Scope and further reading

The single-CPU registration, one root and no fan-out limits are intentional. The benchmark’s shared pages are trusted, even on the device path. The prototype does not redirect Linux cgroup charging, implement native mutex proxy execution or provide a hard bandwidth guarantee. The user-space clock costs matter for small messages.

See [Genode’s base-linux rationale](https://genode.org/documentation/release-notes/20.05), [seL4 passive servers](https://docs.sel4.systems/Tutorials/mcs.html), [the Linux scheduler API](https://docs.kernel.org/6.18/scheduler/sched-ext.html), [mmap-able BPF arrays](https://docs.kernel.org/bpf/map_array.html), [futex wait](https://man7.org/linux/man-pages/man2/FUTEX_WAIT.2const.html) and [the scheduler tracepoint definition](https://github.com/torvalds/linux/blob/v6.18/include/trace/events/sched.h).
