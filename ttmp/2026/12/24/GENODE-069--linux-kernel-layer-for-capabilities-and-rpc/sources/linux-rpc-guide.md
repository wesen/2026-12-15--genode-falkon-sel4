<a id="p01"></a>

# Fast local RPC on Linux

A hands-on implementation guide to Genode-style capabilities, thread handoff and CPU budgets with `sched_ext`.

Start with two Linux processes and a four-byte request. By the end you will know how to measure the cost of a call, influence which thread runs next, and design a service that accounts for work across a chain of callers.

**Engineering brief** · Linux 6.18 reference target · C and eBPF · December 2026

<a id="p02"></a>

## How to use this guide

Assume you can compile C and read a shell script. You can finish the first lab without kernel development experience or elevated privileges. Keep the two PDF listings for the transports separate. They implement the same functions and are alternatives at link time.

| PDF pages | Topic | What you will build or learn |
|---|---|---|
| 03–05 | [The RPC contract](#p03) | Authority, execution and memory ordering |
| 06–11 | [A working baseline](#p06) | Build two transports and read the timings |
| 12–16 | [Scheduling a peer](#p12) | Trace a switch and change dispatch order |
| 17–20 | [Accounting for a call](#p17) | Budgets, nested calls and cancellation |
| 21–24 | [Protected IPC](#p21) | Handles, a device ABI and the Genode adapter |
| 25–27 | [Evaluation](#p25) | Fault tests, benchmarks and handover |
| 28–30 | [Appendices](#p28) | Policy fragment, executable model and sources |

### Three kinds of evidence

**Runnable** covers the C lab on pages 7–11 and the offline replay on page 29. The peers trust each other. They abort on detected errors and rely on an external timeout if a peer disappears.

**Design** means a proposed interface, algorithm or test. Scheduler and module fragments need integration with the selected kernel tree. No custom scheduler, kernel module or Genode port is claimed to have run here.

**Reference** means documented upstream behavior. Links sit next to the relevant decisions. Start with the versioned documentation and compare it with the exact source on your machine.

> First assignment — Reproduce the two runs on page 10 and explain why a faster median can coexist with a slower 99th percentile. Bring the raw samples to review.

<a id="p03"></a>

## What a capability buys you

Imagine a file service that holds two open files. A client may read its own file and must never see the other one. If the service blindly accepts a file number inside a request, the client can simply ask for its neighbor’s file. How can the server tell which object the client has permission to use?

### Follow the authority

A capability is a reference that carries authority. An operating system can maintain a private table for each protection domain, the set of resources a process is allowed to use. Sending the integer 17 to a friend conveys nothing if slot 17 in the friend’s table is empty. A trusted transfer installs a reference in that table and may choose a different slot number.

A Linux file descriptor is a useful analogy. A process can pass an open file description over a Unix socket using `SCM_RIGHTS`. The recipient gets a local descriptor. This is different from Linux privileges such as `CAP_SYS_ADMIN`, which grant categories of operations.

### Why Genode used sockets

Genode’s [20.05 release notes](https://genode.org/documentation/release-notes/20.05) describe a Linux backend using a socket descriptor pair for each capability. The receiving descriptor identifies the invoked object. `epoll` tells the server which descriptor has traffic. The kernel protects that identity from a fabricated value in the message. Check your chosen Genode revision before assuming the representation is unchanged.

Two costs deserve separate experiments. Hundreds of thousands of live objects may stress descriptor limits even when idle. A single hot object may spend most of its time waking a server. A socket pair is an IPC channel. `mmap` creates a memory mapping. They are independent mechanisms.

| Question | Unit of measurement | First comparison |
|---|---|---|
| How many objects fit? | FDs and bytes per live object | Socket pairs vs handle table |
| How quickly is a call served? | Round-trip nanoseconds | Socket vs shared slot |
| Who runs next? | Fraction of eligible switches | FIFO vs preferred wakeup |

> Design rule — Keep the object identity out of untrusted payload bytes. An optimization that lets a caller select another client’s file fails even if every latency number improves.

<a id="p04"></a>

## Follow one call across the CPU

A remote procedure call, or RPC, makes work in another address space look like a function call. Here both address spaces live on the same machine. A process owns memory and resources. Its threads are the units Linux schedules. Start with one thread in each process and pin both to one logical CPU.

**One possible execution** — A publishes and wakes B, then sleeps. B runs on the same CPU, publishes the reply and sleeps. A resumes. A different runnable thread may intervene at either switch.

### Three events that are easy to confuse

**Publication** makes the request visible to B. **Wakeup** makes a sleeping B eligible to run. **Dispatch** gives B the CPU. B could already be runnable when A publishes. In that case the request is real even though no new wakeup occurs. A can also be preempted between waking B and trying to sleep.

The physical execution context includes registers, stack and address space. A scheduling context describes entitlement to CPU time, for example an allowance of 1 ms per 10 ms. A handoff changes who runs next. Priority inheritance raises a worker’s urgency. Budget donation changes whose entitlement the server spends. These are separate choices.

### What Linux can provide

With `sched_ext` a BPF program can prefer a runnable task in a dispatch queue. The Linux scheduler still controls the switch. A software budget can influence future choices. Linux [proxy execution](https://docs.kernel.org/7.2/admin-guide/kernel-parameters.html) addresses kernel-recognized dependencies such as a mutex owner blocking a waiter. Putting an RPC edge in a BPF map does not establish one.

Read [seL4 IPC](https://docs.sel4.systems/Tutorials/ipc.html) for the short-message fast path and [seL4 mixed-criticality scheduling](https://docs.sel4.systems/Tutorials/mcs.html) for passive servers. These are useful semantic targets. Linux continues to manage memory, interrupts, system calls and security.

> Check yourself — If B was already running on another CPU, which operation disappears? There may be no wakeup or same-CPU handoff. Publication and validation still have to happen.

<a id="p05"></a>

## Define the smallest useful protocol

Use one method, `increment(x)`, returning `x + 1` modulo 2³². A sends consecutive integers. B returns one response for each request. A verifies each response before sending another. This is a closed loop with a maximum of one outstanding request. Both binaries run on the same host and use native byte order.

### One word controls ownership

For the shared-memory variant, a slot has two fields. The atomic field `turn` names the current owner. Only the owner may read or overwrite `data`. A is 0 and B is 1. The first request is special because A already owns the empty slot at startup.

| Step | Owner before | Action | Owner after |
|---|---|---|---|
| 1 | A | Write 41 and publish | B |
| 2 | B | Acquire and read 41 | B |
| 3 | B | Write 42 and publish | A |
| 4 | A | Acquire and check 42 | A |

A single bit works because neither side can change ownership twice in a row. If A misses B’s transition back to A, B cannot advance again until A acts. This argument breaks as soon as there is a second caller or A tries to abandon a call and immediately reuse the slot.

### Establish the memory order

Each sender writes the payload and then performs a release store to `turn`. The receiver performs an acquire load that observes that store before reading the payload. On the return trip the reverse ordering also prevents premature overwrite. The wakeup only deals with sleep. A receiver that never entered the kernel still needs the acquire load.

Use Linux on a cache-coherent machine with naturally aligned, lock-free 32-bit atomics implemented by the compiler. The lab uses [GCC atomic built-ins](https://gcc.gnu.org/onlinedocs/gcc/_005f_005fatomic-Builtins.html). A plain `volatile` flag does not establish the ordering. Avoid generalizing this interprocess technique to platforms where atomics use process-private locks.

> Invariant — A writes only while it owns the slot, publishes exactly once and waits for B to return it. B follows the mirror rule. The two values of the turn word distinguish owners, never individual calls.

<a id="p06"></a>

## Prepare a reproducible lab

Use any recent Linux development machine for the first exercise. The commands assume a GNU toolchain, Python 3, GNU coreutils and util-linux. Use a disposable VM with a console for the scheduler. Keep recovery access on a separate CPU when possible. A VM is useful for correctness. It also introduces host scheduling noise.

```sh
uname -a
cc --version | head -1
grep Cpus_allowed_list /proc/self/status
lscpu -e=CPU,CORE,SOCKET,NODE
test -r /sys/kernel/btf/vmlinux && echo "BTF visible"
cat /sys/kernel/sched_ext/state
```

If the last file is missing, continue with the RPC lab. For the scheduler stage boot a kernel with the documented options and expose its sysfs and BTF. A container may hide either interface. BTF is type information used by BPF tooling to interpret kernel structures. Install Clang/LLVM, libelf and zlib development headers, a compatible bpftool, make, pkg-config and the selected Linux source.

### Pin the dependencies

BPF stands for Berkeley Packet Filter. Modern Linux uses this programmable facility for scheduling as well as networking. Use the [v6.18 scheduler documentation](https://docs.kernel.org/6.18/scheduler/sched-ext.html) as the contract for this exercise. Check `CONFIG_SCHED_CLASS_EXT`, `CONFIG_BPF_SYSCALL`, BPF JIT and `CONFIG_DEBUG_INFO_BTF` against its configuration list. Record patch level, distro patches and build ID. Start with matching source for the running kernel. The BPF scheduler interface changes across releases.

| Working directory | Contents to keep in version control |
|---|---|
| `lab/` | Driver, transports, build and statistics scripts |
| `policy/` | Scheduler edits, loader, map schema and replay tests |
| `module/` | Optional device, userspace header and KUnit tests |
| `adapter/` | Pinned Genode revision, build changes and RPC test |
| `runs/` | Manifest, commands and summaries linked to raw data |

> Before measuring — Record CPU model, allowed CPUs, sibling topology, governor, VM status and background load. Choose an allowed CPU. CPU 0 in the examples is a placeholder.

<a id="p07"></a>

## Write the client and server

Save as `driver.c`. The parent is the client. The child becomes the server after `fork`. Each transport supplies four functions. Storing samples in memory keeps formatting and terminal I/O outside the measured interval.

```c
// lab: driver.c
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
typedef uint32_t word;
enum { WARM = 2000, N = 50000 };
static uint64_t ns[N];
void setup(void);
void role(int server);
void put(word x);
word get(void);
static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    return (uint64_t)t.tv_sec * 1000000000u + t.tv_nsec;
}
int main(void) {
    setup();
    pid_t pid = fork();
    if (pid < 0) abort();
    role(pid == 0);
    if (!pid) {
        for (int i = 0; i < WARM + N; i++) put(get() + 1u);
        _exit(0);
    }
    for (int i = 0; i < WARM + N; i++) {
        uint64_t t = now();
        put((word)i);
        word x = get();
        uint64_t dt = now() - t;
        if (x != (word)i + 1u) abort();
        if (i >= WARM) ns[i - WARM] = dt;
    }
    int s;
    if (waitpid(pid, &s, 0) != pid || s != 0) abort();
    for (int i = 0; i < N; i++)
        printf("%llu\n", (unsigned long long)ns[i]);
    return fflush(stdout) || ferror(stdout);
}
```

The server stops after a fixed count. The parent checks child termination and prints one elapsed time per line in nanoseconds. A process abort or a timeout invalidates the entire run.

<a id="p08"></a>

## Start with a Unix socket

Save as `packet.c`. A Unix-domain `SOCK_SEQPACKET` socket preserves message boundaries and order. Creating the pair before `fork` avoids a name registry. Close the unused descriptor in each process so a dead peer can be observed.

```c
// lab: packet.c
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <unistd.h>
typedef uint32_t word;
static int fd[2], peer;
void setup(void) {
    if (socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC,
                   0, fd)) abort();
}
void role(int server) {
    peer = fd[server];
    if (close(fd[!server])) abort();
}
void put(word x) {
    ssize_t n;
    do {
        n = send(peer, &x, sizeof x, MSG_NOSIGNAL);
    } while (n < 0 && errno == EINTR);
    if (n != sizeof x) abort();
}
word get(void) {
    word x;
    ssize_t n;
    do {
        n = recv(peer, &x, sizeof x, MSG_TRUNC);
    } while (n < 0 && errno == EINTR);
    if (n != sizeof x) abort();
    return x;
}
```

### Why check every length?

The test expects one complete word. A zero-length read, unexpected size or send failure invalidates the exchange. `MSG_NOSIGNAL` turns a broken send into a return-value check. The peers always send fixed records. If you later accept arbitrary packets, use `recvmsg` and inspect output `MSG_TRUNC` as well as the returned size.

This is a transport baseline. It omits Genode’s object lookup and capability transfers. See [Unix sockets](https://man7.org/linux/man-pages/man7/unix.7.html) and [receive semantics](https://man7.org/linux/man-pages/man2/recv.2.html).

<a id="p09"></a>

## Replace packets with a shared slot

Save as `slot.c`. The mapping is shared across `fork`. Each process has its own `me`. A futex lets Linux put a thread to sleep only if the 32-bit word still holds the expected value. Interprocess waits must omit `FUTEX_PRIVATE_FLAG`.

```c
// lab: slot.c
#define _GNU_SOURCE
#include <errno.h>
#include <linux/futex.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
typedef uint32_t word;
_Static_assert(__atomic_always_lock_free(4, 0), "atomic u32");
static struct slot { _Alignas(4) word turn; word data; } *s;
static word me;
void setup(void) {
    s = mmap(NULL, sizeof *s, PROT_READ | PROT_WRITE,
             MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (s == MAP_FAILED) abort();
    __atomic_store_n(&s->turn, 0, __ATOMIC_RELAXED);
}
void role(int server) { me = (word)server; }
void put(word x) {
    s->data = x;
    __atomic_store_n(&s->turn, me ^ 1u, __ATOMIC_RELEASE);
    if (syscall(SYS_futex, &s->turn, FUTEX_WAKE, 1,
                NULL, NULL, 0) < 0) abort();
}
word get(void) {
    for (;;) {
        word seen = __atomic_load_n(&s->turn, __ATOMIC_ACQUIRE);
        if (seen == me) return s->data;
        if (syscall(SYS_futex, &s->turn, FUTEX_WAIT, seen,
                    NULL, NULL, 0) < 0 &&
            errno != EAGAIN && errno != EINTR) abort();
    }
}
```

### Why the loop cannot lose a wakeup

Suppose B observes A’s turn, then A publishes and wakes nobody before B enters the kernel. [FUTEX_WAIT](https://man7.org/linux/man-pages/man2/FUTEX_WAIT.2const.html) sees a changed value and returns `EAGAIN`. B reloads and reads the request. If B slept first, [FUTEX_WAKE](https://man7.org/linux/man-pages/man2/FUTEX_WAKE.2const.html) can wake it. Signals and spurious wakes also lead back to the predicate. Waking zero waiters is legal.

<a id="p10"></a>

## Build and run both transports

Work in an empty `lab` directory with the Markdown copy of this guide. Save the three listings by hand or run the following extractor. It reads only the C blocks with a lab filename on the first line. It refuses to overwrite existing files.

```python
from pathlib import Path
import re
md = Path("linux-rpc-guide.md").read_text(encoding="utf-8")
for name in ("driver.c", "packet.c", "slot.c"):
    pattern = r"^`{3}c\n(// lab: " + re.escape(name) + r"\n.*?)^`{3}$"
    code, = re.findall(pattern, md, re.M | re.S)
    with open(name, "x") as out:
        out.write(code)
```

Save the next block as `run.sh`. Execute `CPU=0 sh run.sh` after substituting an allowed CPU. Both processes inherit the affinity. GNU `timeout` bounds a hung test, including a surviving child in the test process group. Run in a fresh directory per trial or archive the two output files before repeating.

```sh
set -eu
cpu=${CPU:-0}
for t in packet slot; do
    cc -O2 -std=gnu11 -Wall -Wextra -Werror driver.c "$t.c" -o "$t"
    timeout -k 2s 20s taskset -c "$cpu" "./$t" > "$t.ns"
    test "$(wc -l < "$t.ns")" -eq 50000
done
```

### Interpret a failure before changing the scheduler

- A compiler failure at the static assertion means the slot implementation is unsuitable for that target. Keep the socket control and choose a supported machine.
- An affinity error usually means the requested CPU falls outside the current cpuset. Read `/proc/self/status` again inside the VM or container.
- An abort means the harness detected a failure. Add error reporting around the failing operation in a debug build. For a timeout, inspect both processes with `strace -f -e futex,sendto,recvfrom` on a short rerun.

> Pass condition — Both executables must exit successfully and each output must contain exactly 50,000 verified measurements. A timeout, truncated file or nonzero exit fails the run regardless of the reported latencies.

<a id="p11"></a>

## Read a latency distribution

Save the block as `stats.py` and run `python3 stats.py` in the output directory. Sort the samples and choose the smallest value that covers the named fraction. This is the nearest-rank convention. Reporting it makes tail comparisons reproducible.

```python
from math import ceil
from pathlib import Path
for name in ("packet", "slot"):
    x = sorted(map(int, Path(name + ".ns").read_text().splitlines()))
    if len(x) != 50000 or x[0] < 0:
        raise ValueError(name)
    def q(p):
        return x[ceil(p * len(x)) - 1]
    print(name, len(x), q(.5), q(.95), q(.99), q(.999), x[-1])
```

### Worked example from the lab

One observed run used Linux 6.18.64 x86-64, GCC 14.2, one allowed logical CPU and the listings above. Values are nanoseconds. The host was shared and its background load was uncontrolled. This environment did not expose the scheduler extension. Use this table to learn how to read the output.

| Transport | Count | p50 | p95 | p99 | p99.9 | Maximum |
|---|---|---|---|---|---|---|
| Packet | 50,000 | 2,955 | 3,155 | 5,519 | 754,635 | 2,988,346 |
| Slot | 50,000 | 2,003 | 2,814 | 10,716 | 733,043 | 2,620,682 |

The median slot call saved 952 ns in this run, yet its p99 took 5,197 ns longer. In another repetition the p99 ordering reversed. A median describes a typical call. The slowest 1% can include an unrelated runnable task, a page fault or a delayed virtual CPU. The samples alone do not identify the cause.

### What the clock includes

The [monotonic clock](https://man7.org/linux/man-pages/man2/clock_gettime.2.html) measures elapsed time across publication, waiting, service and reply. It includes scheduling delays. A thread CPU clock excludes time asleep and answers a different question. Measure back-to-back clock reads separately to estimate instrumentation cost. Keep raw values intact.

> Exercise — At 50,000 samples the top 0.1% contains only 50 calls. Compare the p99 of five independent runs before trying to explain any single maximum.

<a id="p12"></a>

## Prove who ran next

Timing a call cannot tell you whether a third thread ran before B. Record a short diagnostic trace on a disposable machine with permission to use perf. The following example records system-wide scheduling events. Keep it separate from the timing trial and avoid capturing other users’ workloads.

```sh
CPU=0
sudo perf sched record -- taskset -c "$CPU" ./slot > /dev/null
sudo perf sched timehist -i perf.data | head -45
sudo perf script -i perf.data > switches.txt
```

Check which events were recorded with `perf evlist -i perf.data`. Use [event tracing](https://docs.kernel.org/trace/events.html) to inspect field names on this kernel. Record `sched:sched_wakeup` and `sched:sched_switch` explicitly with `perf record -a -e sched:sched_wakeup -e sched:sched_switch` if missing. A system-wide capture can be large. Reduce `N` and `WARM` together in a separate build.

### Work through an illustrative trace

| Time in µs | Event on CPU 2 | Interpretation |
|---|---|---|
| 0.0 | A publishes request 81 | Application marker |
| 0.5 | B wakes | B becomes runnable |
| 0.9 | A blocks and switches to X | A handoff opportunity missed |
| 3.4 | X switches to B | B waited 2.9 µs after waking |
| 4.2 | B wakes A | Reply is available |
| 4.5 | B blocks and switches to A | Return handoff observed |

### Construct the denominator first

In a diagnostic build emit sequence, TID, direction and monotonic timestamp at publication and acceptance into preallocated per-thread arrays. Align trace clocks before joining. The original program emits elapsed times only. Record lost events and discard ambiguous joins with a count.

Count a request opportunity when A woke sleeping B, both remained eligible on the same CPU and A then switched out blocked before B ran. Count a hit if that switch names B as next. Classify preemption before block, migration, already-awake peers and missing events separately. Repeat with roles reversed for replies. Report hits, opportunities and total calls side by side.

<a id="p13"></a>

## Learn the scheduler’s control points

The Linux scheduler chooses a runnable thread. A BPF scheduler loaded through `sched_ext` implements policy for one scheduling class. BPF is a restricted execution environment. The kernel verifies programs before loading them. A userspace loader installs callbacks through a table called `sched_ext_ops` and keeps an attachment alive.

### Follow a waking thread

| Callback | What you can learn or decide | Common mistake |
|---|---|---|
| `select_cpu` | Suggest a legal CPU at wakeup | Expecting it for every pinned task |
| `enqueue` | Insert an eligible task into a queue | Assuming all wakeups arrive here |
| `dispatch` | Supply work if local and global queues do not | Moving tasks twice |
| `running` | Begin an observed scheduling interval | Equating this with request arrival |
| `stopping` | End an interval and record runtime | Treating preemption as a reply |
| `quiescent` | Observe loss of runnable state | Inferring a specific RPC dependency |

A dispatch queue, or DSQ, holds runnable work. The CPU consumes its local queue first. The built-in global queue supplies more work. A scheduler can also create custom queues. Direct insertion from `select_cpu` may bypass `enqueue` entirely. A pinned thread may skip CPU selection. Therefore neither hook alone is a complete RPC event stream.

### Choose one path for the lab

Use a single allowed CPU for all participating threads and one local FIFO queue. In the reference policy, avoid early insertion in `select_cpu`. Every ordinary enqueue goes to the local tail. Only the experimental policy can move a verified candidate to the head. Keep the queue and slice choices identical otherwise.

Newer [upstream scheduling documentation](https://docs.kernel.org/scheduler/sched-ext.html) describes proxy execution where the running and stopping callbacks can track the donor even when a different thread physically runs. Keep native proxy behavior out of the first experiment. Audit the running kernel before interpreting any callback as physical CPU usage.

> Correction to a tempting shortcut — Assigning B a slice equal to A’s remaining time merely requests a slice. If A keeps the original balance, the experiment has counted the same CPU allowance twice.

<a id="p14"></a>

## Bring up a partial scheduler

Start from the example shipped in your matching Linux source. Keep the loader, licensing, generated headers, exit reporting and build rules together. In a throwaway Git worktree, edit the example in place so its generated skeleton still matches. Keep a clean copy to compare.

```sh
# In the matching Linux source tree
git describe --always --dirty
make -j4 -C tools/sched_ext
grep -nE 'SCX_OPS_DEFINE|select_cpu|enqueue|dispatch|flags' \
    tools/sched_ext/scx_simple.bpf.c
cat /sys/kernel/sched_ext/state
```

If the build cannot find a BPF target, check that your Clang supports BPF. If the verifier rejects a helper, compare the source and running kernel before changing the policy. Capture the first verifier error.

### Make the control scheduler first

1. In `scx_simple.bpf.c` set the operations table’s `.flags` to `SCX_OPS_SWITCH_PARTIAL` and its `.name` to `"rpc_fifo"`. Without partial mode a scheduler can take over ordinary tasks system-wide. Build first and load only the edited policy.
2. Keep the existing registration macro. Replace the selection body with `return prev_cpu;` for this pinned experiment. Replace the enqueue body with `scx_bpf_dsq_insert(p, SCX_DSQ_LOCAL, SCX_SLICE_DFL, enq_flags);` using the actual parameter names. Remove custom DSQ creation, dispatch and virtual-time callbacks as a unit. Retain exit handling and any counters the loader still expects.
3. Rebuild. If no other scheduler is active, start `sudo tools/sched_ext/build/bin/scx_simple` in a dedicated VM terminal. Check `/sys/kernel/sched_ext/root/ops` for `rpc_fifo`. An untouched example may attach globally. Verify the flag in source before starting.
4. In the lab directory, with [chrt](https://man7.org/linux/man-pages/man1/chrt.1.html) supporting `--ext`, run `timeout 20s taskset -c 0 chrt --ext 0 ./slot > fifo.ns`. Confirm both peers actually enter the class via `/proc/TID/sched` and callback counters in a longer diagnostic run. Older tools need a small launcher that calls `sched_setscheduler(0, SCHED_EXT, &param)` with zero priority before exec.

> Recovery drill — Stop the loader with Ctrl-C during a run. Check that scheduler state returns to disabled and calls still finish. Preserve any verifier or watchdog diagnostics. A fallback run cannot count as a policy measurement.

<a id="p15"></a>

## Prefer a peer without starving others

First test a deliberately weak predictor. In a dedicated VM, have the loader register only the two test TIDs. Treat a wakeup of either participant as a candidate. This estimates the benefit of favoring the pair. A timer or signal can also wake a participant. Label the result “pair preference” until you add transaction metadata.

### A bounded enqueue decision

Below is policy pseudocode for the pinned CPU. `take_credit` uses one per-CPU counter, shared by both directions. Initialize it to four. A normal enqueue still honors flags supplied by the core. The experimental policy only adds a head flag.

```text
enqueue(p, flags):
    ordinary = flags
    if (flags & SCX_ENQ_WAKEUP) and registered(p):
        if take_credit() and generation_is_live(p):
            flags = ordinary | SCX_ENQ_HEAD
            preferred += 1
        else:
            denied += 1
    scx_bpf_dsq_insert(p, SCX_DSQ_LOCAL, SCX_SLICE_DFL, flags)

running(p):
    if p is the registered background probe:
        credits = 4
```

With just A and B, replenish after a fixed CPU-time window or use a separate control run with the background probe. Choose the rule in advance. For the three-thread test, keep the probe runnable and in `SCHED_EXT` on the same CPU. When credits reach zero, ordinary tail insertions allow the probe to reach the front. This is an experimental bound on added preferences, not a hard service guarantee.

### Why avoid preemption initially?

A is about to block. If the policy forces preemption while A is still in its wake syscall, B can run, reply and block before A begins its wait. That may help or hurt. Isolate `SCX_ENQ_PREEMPT` in a subsequent variant and count preemptions separately. A CPU kick requests rescheduling and cannot guarantee the next thread.

> Diagnostic — If the head policy never fires, inspect registration, wakeup flags and selection bypasses. If it fires but changes nothing, measure how often the normal queue already chose B. There is little to improve on an empty queue.

<a id="p16"></a>

## Connect a call to a scheduling hint

The scheduler sees tasks. The RPC layer knows that call 81 authorizes a particular server to run for a particular client. Prefer an explicit handover of that information. Inferring the dependency from whatever task happens to be current in `enqueue` can misidentify a remote wakeup.

### Build a cooperative registration path

Give the privileged loader a local control socket. Have each single-threaded worker connect after `fork`, report its role and wait at a start barrier. Verify peer credentials and expected process identity. Keep the socket open throughout the run. A loader can hold a [pidfd](https://man7.org/linux/man-pages/man2/pidfd_open.2.html) to observe each process exit. A pidfd alone does not protect a stale map entry keyed by a number.

A skeleton is generated C code that gives the loader typed access to its BPF programs and maps. Use a hash map created through that skeleton. In the loader, obtain its FD from the loaded map and use `bpf_map_update_elem` before releasing the barrier. In the BPF callback, use `bpf_map_lookup_elem` and check for a null return. Keep administrative writes outside participant control.

| Record | Fields | Writer and lifecycle |
|---|---|---|
| Member | TID, task birth identity, role, run ID | Loader inserts at barrier and deletes on exit |
| Pending hint | Target identity, call ID, direction, expiry | Cooperative publisher or trusted IPC hook |
| Observations | Hits, misses, rejected hints, overruns | Per-CPU BPF counters read after trial |

### Upgrade to one hint per transaction

In the lab, a wrapper can send an event to the loader and wait for acknowledgment before the ordinary publish and wake. This adds an extra RPC. Use it for validation, never as an invisible cost. For a lower-overhead variant, instrument the wrapper with a BPF uprobe that records the intent before wake. Correlate with the eventual switch and count unmatched hints.

Consume a matching generation at most once. Reject expired or mismatched records. Clear hints on reply, cancellation, detach and worker death. If you cannot validate task birth identity against the live task, use per-task storage or disable the preference. Untrusted code can forge a userspace event. The protected design on page 23 moves publication into the IPC implementation.

<a id="p17"></a>

## Give a call one CPU budget

Start with an accountant that cannot affect scheduling. Let a client earn 1,000 µs of preferred execution every 10,000 µs. Use fixed windows starting at a recorded monotonic epoch. This is a proposed policy. It neither changes Linux cgroup CPU charging nor creates a `SCHED_DEADLINE` reservation.

### Calculate the balance on paper

A uses 100 µs, calls B, and B uses 150 µs before calling C. C uses 200 µs. On C’s reply the chain has spent 450 µs. B may now spend from the same remaining 550 µs. The return itself creates no credit.

**Budget breakdown** — A spends 10%, B spends 15%, C spends 20% and the chain retains 55% of the original 1,000 µs.

| Concept | Changes when | Survives a nested call? |
|---|---|---|
| Thread identity | A different worker executes | Each thread keeps its own |
| Root budget ID | A new independent request starts | Yes, copy only the ID |
| Current holder | A validated call or reply transfers it | Exactly one at a time |
| Window number | Time crosses a period boundary | Yes, without carrying credit |

### Set the accounting contract

For each root keep epoch, period, quota, window index, spent time, overrun and current holder. Compute `remaining = max(0, quota - spent)` with a comparison before unsigned subtraction. Keep the true spent value even after exhaustion. Never reset the balance merely because a client creates another request.

Use the first version as a shadow ledger, recording decisions without applying them. Compare total measured CPU time with the sum assigned to roots, neutral service and unclassified work. If those totals cannot be reconciled on a deterministic replay, making the ledger influence dispatch will hide the bug.

> Key test — After C replies, ask both A and B how much credit they can use right now. Only B can spend. A is waiting. A balance displayed twice in a debugger must refer to the same record.

<a id="p18"></a>

## Turn callbacks into an accountant

One execution interval starts when the scheduler reports a task running and ends when it reports that task stopping. A server can handle several requests inside one interval. Getting the owner only at the end would charge the entire interval to the last request.

### Split at ownership boundaries

```text
start(t, clock):
    open[t] = (clock, active_root(t), generation(t))

split_or_stop(t, clock, next):
    old = remove_open_interval(t)
    if missing(old) or clock < old.clock:
        record_gap_and_suspend_preference(t)
        return
    attribute(old.root, old.generation, old.clock, clock)
    if next exists: open[t] = (clock, next.root, next.generation)
```

For deterministic tests use synthetic nanosecond timestamps. For a first live approximation use the same monotonic BPF clock on all boundaries. Time between callbacks may include interrupts, VM descheduling and instrumentation. Label this metric elapsed time while selected. Compare it with per-thread CPU clock deltas over an entire controlled run. Never subtract clocks with different origins.

A more precise implementation may sample the task’s cumulative scheduler runtime where accessible and current. Check update order in the pinned kernel. If sub-interval boundaries cannot be sampled consistently, keep shadow accounting, report gaps and disable budget decisions for that chain.

### Cross a replenishment boundary

Suppose a selected interval spans [9,950, 10,080) µs with 10,000 µs periods starting at zero. Charge 50 µs to the old window and 80 µs to the new one. Record old overruns before discarding unused credit. Keep callback work bounded. An interval crossing many windows goes to offline reconciliation with preference suspended.

For the single-CPU experiment, serialize ledger mutation in a tested callback path. Store per-CPU counters separately. Do not hold a BPF lock while dispatching. A multicore extension needs a validated exclusive claim on a root, plus a policy for failed claims, before trying to share balances.

> Promotion test — With a quota of 100 and elapsed work of 130, remaining must be 0 and overrun 30. Halving the slice cannot erase the overrun already incurred.

<a id="p19"></a>

## Transfer a budget through nested calls

Model one synchronous call chain as a bounded stack of frames. A frame holds the call ID, parent generation, caller, callee and the callee’s previous active root. The root record has one current holder. Use a maximum depth of eight for the prototype and reject cycles. The limit keeps verification and cleanup bounded.

### Offer, accept, nest and return

1. **Offer.** A publishes a request for B. Record a pending edge. A retains its root until its charged interval is closed. A wakeup alone cannot transfer ownership because A might still be running.
2. **Accept.** Once A is confirmed blocked on this call and B accepts the matching generation, move the holder from A to B. Save B’s prior context. On multicore systems, B might start early. Charge that work to B or a neutral account until both facts are known.
3. **Nest.** B calls C. Push a frame referring to the original root. Reject a repeated active task or a busy callee. For v1 allow one live request per worker and no fan-out.
4. **Return.** Close C’s interval before restoring its previous root. Pop exactly the matching frame and restore B as holder. Repeat for B’s reply to A. A preemption closes an interval while leaving the frame intact.

### What can be implemented without a patch?

The cooperative prototype can replay these events and use a confirmed positive balance to grant future head insertions. A simple futex or a generic `stopping` callback cannot prove why A slept. When the edge is uncertain, charge it as unclassified and use ordinary scheduling. A module can supply transaction events, but must still handle a wake racing with the actual sleep.

On each eligible wake, look up the validated holder, compute remaining credit and allow a head insertion only when both root budget and page 15 credits are positive. Cap the requested preferred slice at the lesser of remaining budget and the configured slice. When credit runs out, stop adding preferences. Keep ordinary dispatch available so a server can finish, release resources and wake callers. Hard bandwidth enforcement would require a separate design for replenishment, blocking dependencies and admission control.

> Review exercise — A wakes B but obtains a cached reply before sleeping. Cancel the offer and leave A as holder. Treating every wake as acceptance would temporarily let two runnable threads spend the same balance.

<a id="p20"></a>

## Make cancellation unambiguous

The shared slot cannot be safely reused after timeout. A delayed server may still write a reply into it. For a recoverable transport, give each request a distinct lifetime. Make one protected transaction record the authority on whether the call is still live.

| Current state | Allowed transition | Consequence |
|---|---|---|
| New | Queued | Hold endpoint and caller references |
| Queued | Accepted or cancelled | Bind a worker or remove queued work |
| Accepted | Replied, cancelled or peer died | Exactly one terminal outcome wins |
| Terminal | Retired | Only after all outstanding users drain |

### Race a deadline against a reply

Use an absolute monotonic deadline. Arm a deadline timer or use a timed wait so an idle peer cannot leave a call pending forever. At acceptance and reply, check the deadline under the same lock that protects the state. If already expired, transition to timed out. Otherwise the first successful state change wins. Wake the caller after publishing that result. A signal interrupting a wait must recheck the protected state before choosing cancellation.

If cancellation wins after acceptance, invalidate the reply token. Revoke the budget offer or holder, close the old accounting interval at a validated boundary and charge residual work to the server. Keep the caller’s preference suspended until that handback is confirmed. Never give the caller and an executing server simultaneous use of one root.

### Define what the application sees

- Use `ETIMEDOUT` for a missed deadline and `EPIPE` for a lost peer. A stale or duplicate reply returns `ESTALE`. These are proposed library error conventions.
- A lost reply cannot prove that the server did nothing. Retrying a withdrawal can debit an account twice. Use a persistent idempotency key or query the operation’s result before retrying.
- On a broken nested chain, invalidate downstream tokens, unwind frames deepest first and release each held reference once. Keep detached worker costs visible.

> Fault injection — Pause B after it increments a counter. Let A time out and start a fresh call. Resume B. The old reply must fail, the new buffer must stay intact and the original counter increment must remain observable.

<a id="p21"></a>

## Design a protected capability table

Move to a kernel module only if measurements or your trust model justify it. The lab’s shared page lets either peer overwrite every field. A protected backend must check authority independently of any user-supplied identifier.

### Resolve a local handle

Give each participating address space a device session. Encode a 32-bit index and a 32-bit generation in the handle. An entry also contains rights, an endpoint reference, an immutable badge and a revocation domain. Resolve under the table lock, validate generation and rights, then take a live object reference before unlocking. Retire a slot permanently if its generation would wrap.

| Local handle | Rights | Destination | Trusted badge |
|---|---|---|---|
| A, slot 17, gen 4 | CALL, GRANT | Service E | 91 |
| D, slot 3, gen 8 | CALL | Service E | 91 |
| S, slot 2, gen 1 | RECEIVE | Service E | Server endpoint |

A grants D a restricted copy. The kernel checks that A has grant authority and that the new rights are a subset. A server-authorized mint operation alone selects a new badge. D can invoke object 91 but cannot grant it onward. S obtains the badge from the validated entry, ignoring any badge claimed in request data.

### Delete, revoke and delegate

Delete removes one local reference. For v1 choose coarse revocation. All copies share a domain with an epoch. Incrementing it invalidates old copies at subsequent validation. Recheck queued calls at acceptance and reject stale epochs. Let accepted calls finish under the policy on page 20. Independent subtree revocation needs a derivation structure and more tests.

Bootstrap across sessions by passing a one-use export FD via `SCM_RIGHTS`. Import atomically consumes the protected export record and installs a new entry. Duplicated FDs must share that consumed bit. Apply quotas to exports, entries and queued bytes. A copied handle alone cannot cross the boundary.

> Security boundary — A capability restricts access through this service. Processes with ordinary Linux authority may have other routes to the resource. Keep the host kernel and any privileged broker in the trust model.

<a id="p22"></a>

## Specify the device interface

An out-of-tree module adds kernel code without a kernel source patch. Treat it as privileged software tied to a tested kernel build. Use an ordinary device FD for one session and fixed-size ioctl records for small requests. Keep the first method inline and limit requests and replies to 64 bytes each.

### Proposed userspace ABI

```c
/* Design sketch. All reserved fields must be zero. */
#include <linux/types.h>
struct rpc_call_v1 {
    __aligned_u64 handle;
    __aligned_u64 request_id;
    __aligned_u64 deadline_ns;
    __u32 in_len;
    __u32 out_len;
    __u32 flags;
    __u32 reserved;
    __u8  data[64];
};
```

Define `request_id` as caller-chosen, unique among the session’s live calls. Use a separate kernel-generated token for replying. Define `out_len` as capacity on input and used length on success. Require a finite absolute `CLOCK_MONOTONIC` deadline for v1. Reject oversize input, unsupported flags and nonzero reserved bytes before allocating work.

| Proposed operation | Contract on success |
|---|---|
| CREATE / MINT | Return receiver handle or badged call handle |
| CALL | Submit once, sleep, return validated reply bytes |
| RECEIVE | Return trusted badge, request and single-use token |
| REPLY | Consume token and wake matching caller |
| EXPORT / IMPORT | Transfer restricted authority via a temporary FD |
| DELETE / REVOKE | Drop a reference or invalidate a domain |

Follow the [Linux ioctl guide](https://docs.kernel.org/driver-api/ioctl.html). Allocate distinct command numbers, use `_IOWR` with the structure type where both directions apply and use a new command for incompatible changes. Assert size and offsets in 32- and 64-bit builds. Zero output padding and unused payload bytes. Keep syscall failures separate from application status.

> Implementation order — Implement CREATE, MINT and a two-thread loopback call first. Add cross-session import next. Combine REPLY and RECEIVE only after separate operations pass. A combined operation must expose whether the reply committed if the receive is interrupted.

<a id="p23"></a>

## Implement the transaction lifetime

Start with a misc character device, `file_operations` and a private session on open. Bind the session to the opener’s address space with a properly held identity reference. Reject use from another address space after FD passing, fork or exec. Threads sharing that address space may cooperate. Declare final file release, explicit shutdown and per-call deadlines separately. A duplicate FD can delay final release.

### Choose one serialization point

Begin with one mutex per endpoint guarding its FIFO, accepted set and terminal decisions. Keep the table lookup separate by acquiring a reference before taking the endpoint mutex. Serialize revocation checks with acceptance using a consistent order, for example domain lock then endpoint lock. On a receive path that starts from the queue, pin the candidate, drop the queue lock, acquire in order and revalidate.

```text
CALL:    copy and validate input; acquire a live endpoint reference
         allocate a refcounted request and a waiter
         lock; validate again; link request; unlock; wake receiver
         wait on terminal predicate with remaining deadline
         lock; resolve timeout, interruption or reply; unlock
         copy result if committed; drop caller reference

REPLY:   copy reply to bounded kernel storage
         lock; verify worker, token, state and deadline
         commit exactly one terminal state; invalidate token
         unlock; wake caller; drop worker reference
```

Use wait-queue helpers with a properly synchronized predicate and recheck state after each wake. Keep user copies outside critical sections. A failed receive copy must terminally fail the pinned request or safely requeue it before a token becomes usable. A failed client output copy after commit cannot undo service effects.

### Publish trusted events

Capture session, worker, request generation and a monotonic event number under the same serialization as each transition. For a prototype, publish a module tracepoint before waking the peer. Match events by generation and reject reordered or missing records. Never depend on tracing for IPC progress. A module kfunc needs separate registration, verifier compatibility and lifetime review.

> Teardown test — Close the server while one call is queued and another is accepted. Both callers must wake or reach a finite deadline. Confirm all queue, waiter, timer and worker references drain before unload.

<a id="p24"></a>

## Integrate with Genode incrementally

Start from [Genode’s source repository](https://codeberg.org/genodelabs/genode) and pin a revision in the run manifest. Read the [Base API](https://genode.org/documentation/api/base_index) and [inter-component communication chapter](https://genode.org/documentation/genode-foundations/25.05/architecture/Inter-component_communication.html). Genode exposes typed RPC objects, entrypoints that dispatch requests, asynchronous signals and shared memory. The first port should change only a small synchronous path.

```sh
# From a pinned Genode checkout
git rev-parse HEAD
git grep -nE 'ipc_call|ipc_reply|reply_wait' -- repos/base-linux
git grep -nE 'socketpair|epoll|SCM_RIGHTS' -- repos/base-linux
git grep -n 'Rpc_entrypoint' -- repos/base/include
```

### Trace one scalar method before editing

Build a stock Linux-hosted client and server for `increment`. Trace object registration, marshalling, transport call, entrypoint dispatch and teardown. Keep a second managed object that returns a different value. Wrong-object delivery can otherwise hide behind correct arithmetic.

| Existing responsibility | Proposed adapter |
|---|---|
| Create and manage an RPC object | Allocate badge and bind it to the entrypoint |
| Marshal a scalar request | Preserve the framework’s method and byte layout |
| Invoke a native capability | Resolve a session handle and perform CALL |
| Receive and reply | Use kernel badge, dispatch, then consume reply token |
| Dissolve the object | Remove the badge mapping and revoke authority |

Keep the stock path selectable at build or session creation time. Never silently replay a failed live call through a different backend. Move capability arguments only after scalar calls pass. Transfer references out of band, enforce the maximum count, unwind partially installed handles on failure and preserve object identity when a capability returns to its owner.

Review bootstrap and seccomp rules. Arrange for the owning process to establish its session before confinement, or use a narrowly authorized setup path. Do not disable the sandbox to make a device open succeed. A normal Linux client needs matching serialization and authority. Sharing the same device alone does not make its C structs compatible with Genode RPC.

<a id="p25"></a>

## Test the paths that almost work

Build a small deterministic state-machine test before injecting faults into live processes. Model each request, reference, token, owner and balance. At every step assert at most one terminal decision, at most one current budget holder and no reference to a freed object. Generate short event permutations and retain the smallest failing sequence.

| Inject this event | What must be true afterward |
|---|---|
| Publish between load and futex wait | Receiver retries without losing the message |
| Signal a waiting peer repeatedly | Exactly one validated reply or explicit failure |
| Kill B before and after acceptance | Finite client exit and no orphaned authority |
| Replay a reply after slot reuse | Old generation cannot finish the new call |
| Race import of duplicated export FDs | At most one import succeeds |
| Revoke during queueing | No stale acceptance after revocation commits |
| Force a user-copy fault | No exposed kernel bytes or stranded waiter |
| Detach scheduler in a nested call | RPC progresses and preference state is discarded |
| Change affinity or recycle a TID | Registration fails closed for preference |
| Run a third, CPU-bound task | Measure service gaps and record any starvation |

### Divide the tests by execution environment

Run the shared-slot test with random delays just before the futex syscall and immediately after each publication. Use an external watchdog. Killing a peer in the baseline is expected to require that watchdog. Require self-contained recovery only after the transaction layer is implemented.

For the BPF scheduler, feed synthetic transitions into the userspace model, then compare real event logs with its decisions. Track rejected map lookups, missing callbacks, unmatched accepted calls and scheduler exits. A run with unresolved accounting gaps may validate IPC, but cannot validate donation.

For the device, use [KUnit](https://docs.kernel.org/dev-tools/kunit/index.html) for object lifetime and state changes. Use [KASAN](https://docs.kernel.org/dev-tools/kasan.html), [KCSAN](https://docs.kernel.org/dev-tools/kcsan.html) and [lockdep](https://docs.kernel.org/locking/lockdep-design.html) in dedicated test kernels. Debug builds change timing. Separate them from performance runs.

> Regression rule — Every defect gets a short reproducer, the invariant it violated and a test that fails on the previous revision. A large successful stress run cannot substitute for a controlled race.

<a id="p26"></a>

## Run a comparison you can defend

Change one mechanism at a time. The initial C program changes transport only. The next experiment keeps the slot unchanged and swaps scheduler policies. Add registration and tracing overhead to the control whenever they also occur in the measured variant.

| Variant | Fixed conditions | Question answered |
|---|---|---|
| Packet and slot on fair scheduling | Same driver, CPU, payload | Does transport matter? |
| Slot, partial FIFO | Same two enrolled workers | What does the BPF control cost? |
| FIFO plus head placement | Same DSQ, slices and probe | Did B run next more often? |
| Preference plus shadow ledger | Same event feed and credits | How much does accounting cost? |
| Ledger with preferences gated | Same workers and demand | Does root credit affect service? |
| Stock vs adapted Genode | Same objects and method | What survived integration? |

### Vary contention and topology

Use at least five independently started runs per variant as an initial screen. Alternate or randomize the order. Save raw samples per run. Repeat on one logical CPU, separate physical cores and, when available, SMT siblings. The page 15 local policy only applies to the pinned case. In other placements measure wake-to-run delay and migrations separately.

Introduce a same-class background worker that records its largest gap between progress markers. Then test multiple clients with independent slots and a defined server queue. Use a fixed arrival schedule for overload experiments and count late submissions. A closed loop stops offering work during a stall, which can hide queueing delay.

### Measure descriptor scaling separately

For each backend create 1, 100, 1,000 and 10,000 live objects up to the configured limit. Record per-process FD counts, per-object creation cost, memory and teardown time. Include failed allocations. Distinguish userspace RSS from kernel memory. Compare the slope between successive counts and verify cleanup returns to baseline.

> Decision rule — Before running, agree on an acceptable p99, probe service gap and CPU overhead for the intended workload. Report the distribution across runs, sample counts, failures and trace losses. A higher hit rate alone cannot justify a slower service.

<a id="p27"></a>

## Deliver the project in reviewable stages

Each stage should leave a working system that the next engineer can run without later stages. Keep a short design record with the evidence that justified each addition.

| Stage | Review artifact | Exit condition |
|---|---|---|
| 1. Transport | C listings, raw runs, setup manifest | Verified calls on both paths and a lost-wakeup explanation |
| 2. Observation | Joined trace and counter definitions | Hand-classified calls match automated counts |
| 3. Scheduling | Partial FIFO and bounded preference diff | Background progress, clean detach, repeatable comparison |
| 4. Accounting | Replay model and event ledger | No double debit or credit after nesting, timeout or refill |
| 5. Protected IPC | ABI, lifetime diagram and fault tests | No unauthorized access or leaked request references |
| 6. Genode | Two-object RPC demo on both backends | Matching semantics and measured resource use |

### Decide whether to go further

If wait time is negligible and copying dominates, optimize payload layout or batch work. If the primary cost is descriptor pressure, prototype handle multiplexing with an explicit trust model. If repeated queue interference dominates, continue scheduler experiments. Keep the smallest design that satisfies the stated workload.

If the requirement is an atomic targeted switch, kernel-enforced cross-process budget transfer or hard execution bounds, write down that stronger contract. The unmodified-kernel experiment has no way to force all three. A kernel change or a different execution environment becomes a separate design decision.

### What the handover must say

Include the exact Linux and Genode revisions, configuration, loader command, rollback steps, policy limits, failed runs and unresolved races. State who can create or revoke authority. Identify how to disable experimental preference without changing service semantics. Include one annotated successful call and one failed call with all references accounted for.

> Final review question — With the BPF loader stopped, can an ordinary client still complete a call, observe peer failure and be denied access to an unauthorized object? The protected design should answer yes to all three.

<a id="p28"></a>

## Appendix A · A queue policy to adapt

This fragment replaces the enqueue and running logic of the partial scheduler on page 14. It is an untested integration example for an isolated VM. Enroll exactly three tasks on one CPU. Name the two slot processes `slot` and the probe `yes`. Their first letters tag the roles in this disposable test. Any task can change its name. Never use this shortcut to decide authority or to share a host with other users.

```c
/* In the example's BPF translation unit, before the ops table. */
static volatile u32 credits = 4;
const volatile bool prefer = false;

void BPF_STRUCT_OPS(rpc_enqueue, struct task_struct *p, u64 flags)
{
    bool candidate = p->comm[0] == 's' && (flags & SCX_ENQ_WAKEUP);
    if (candidate && credits) {
        credits--;
        if (prefer)
            flags |= SCX_ENQ_HEAD;
    }
    scx_bpf_dsq_insert(p, SCX_DSQ_LOCAL, SCX_SLICE_DFL, flags);
}

void BPF_STRUCT_OPS(rpc_running, struct task_struct *p)
{
    if (p->comm[0] == 'y')
        credits = 4;
}
```

Set `.enqueue = (void *)rpc_enqueue` and `.running = (void *)rpc_running`. Retain the partial flag and the no-insert selection callback. For two separate builds change `prefer` from false to true. This keeps credit bookkeeping in the control. The counter assumes serialized callbacks on one CPU. Replace it with per-CPU state and explicit registration for further work.

### Run a contention check

Rebuild a short diagnostic slot binary with `WARM = 10, N = 100`. Each switch to a busy peer may cost a full time slice. Start `timeout 30s taskset -c 0 chrt --ext 0 yes > /dev/null` in one terminal. Run the enrolled slot command from page 14 in another. Verify all three TIDs in the trace. Use the probe on page 26 for service gaps.

> Expected result — Between starts of the probe, the policy adds at most four head insertions. A wakeup that bypasses enqueue consumes no credit. Measure actual switches before claiming any change in handoff rate.

<a id="p29"></a>

## Appendix B · Replay a nested call

Run this model with `python3 replay.py` and assertions enabled. It consumes already validated transitions and exact synthetic timestamps. The gap between 450 and 9,950 represents time spent off CPU. The model deliberately does no live scheduling.

```python
# replay.py - synthetic microseconds, one CPU, one root
from collections import Counter
spent = Counter()
stack = ["A"]
period, quota, end = 10000, 1000, 0

def charge(who, start, stop):
    global end
    if who != stack[-1] or start < end or stop < start:
        raise ValueError("holder or interval")
    end = stop
    while start < stop:
        w = start // period
        edge = min(stop, (w + 1) * period)
        spent[w] += edge - start
        start = edge

def call(child):
    if child in stack or len(stack) >= 9:
        raise ValueError("cycle or depth")
    stack.append(child)

def reply(child):
    if len(stack) == 1 or stack[-1] != child:
        raise ValueError("unexpected reply")
    stack.pop()

charge("A", 0, 100)
call("B")
charge("B", 100, 250)
call("C")
charge("C", 250, 450)
reply("C")
assert stack[-1] == "B" and quota - spent[0] == 550
reply("B")
charge("A", 9950, 10080)
assert spent == {0: 500, 1: 80}
charge("A", 10080, 11080)
assert max(0, quota - spent[1]) == 0
assert spent[1] - quota == 80
print("ok", dict(spent))
```

Expected output is `ok {0: 500, 1: 1080}`. For a negative test, replace `reply("C")` with `reply("B")`. The model must reject the out-of-order return. Next add a cancelled-generation set and prove that a delayed reply cannot pop the new frame.

<a id="p30"></a>

## Reading guide and source map

Use the pinned material to reproduce the experiment. Consult the rolling documentation only after identifying differences. Links throughout this guide lead to the corresponding reference.

### RPC semantics and authority

- [Genode 20.05 release notes](https://genode.org/documentation/release-notes/20.05) explain the security motivation for socket descriptors and the scaling trade-off. Search for “seccomp”.
- [Genode Foundations](https://genode.org/documentation/genode-foundations/25.05/architecture/Inter-component_communication.html) separates synchronous RPC, signals and shared memory. Draw where authority crosses in each.
- [seL4 IPC](https://docs.sel4.systems/Tutorials/ipc.html) and [MCS](https://docs.sel4.systems/Tutorials/mcs.html) show endpoint badges, reply objects and passive servers. Compare the role of a scheduling context with a time slice.

### Linux interfaces and measurements

- [Unix sockets](https://man7.org/linux/man-pages/man7/unix.7.html), [shared mappings](https://man7.org/linux/man-pages/man2/mmap.2.html) and [memfd creation](https://man7.org/linux/man-pages/man2/memfd_create.2.html) cover the transition from related processes to separately started peers.
- [Futex operations](https://man7.org/linux/man-pages/man2/futex.2.html), [CPU affinity](https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html) and [perf sched](https://man7.org/linux/man-pages/man1/perf-sched.1.html) explain waiting, placement and trace interpretation.
- [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) documents CPU controls and accounting. Compare the CPU controller’s statistics with the software ledger.

### Scheduling and BPF

- [Linux 6.18 sched_ext](https://docs.kernel.org/6.18/scheduler/sched-ext.html) covers the examples, queues, callback order and ABI caveats. Compare with [rolling documentation](https://docs.kernel.org/scheduler/sched-ext.html) before porting.
- [libbpf lifecycle](https://docs.kernel.org/bpf/libbpf/libbpf_overview.html), [BPF hash maps](https://docs.kernel.org/bpf/map_hash.html) and [the verifier](https://docs.kernel.org/bpf/verifier.html) explain loading, state and rejection diagnostics.
- [Scheduler flag index](https://docs.ebpf.io/linux/program-type/BPF_PROG_TYPE_STRUCT_OPS/sched_ext_ops/) is a convenient secondary reference. Confirm each flag and helper against the chosen kernel.

### Optional kernel work

- [External module builds](https://docs.kernel.org/kbuild/modules.html), [ioctl design](https://docs.kernel.org/driver-api/ioctl.html) and [reference counting](https://docs.kernel.org/core-api/kref.html) cover the public interface and lifetime rules.
- [Wait queues](https://docs.kernel.org/driver-api/basics.html) and [BPF kfuncs](https://docs.kernel.org/bpf/kfuncs.html) explain two separate responsibilities, sleeping safely and exposing a controlled kernel operation to BPF.

For an external module named `capipc.c`, put `obj-m := capipc.o` in its Kbuild file. From that directory run `make -C /lib/modules/$(uname -r)/build M="$PWD" modules` with matching kernel development files. Review signing and load policy before testing in a VM.
