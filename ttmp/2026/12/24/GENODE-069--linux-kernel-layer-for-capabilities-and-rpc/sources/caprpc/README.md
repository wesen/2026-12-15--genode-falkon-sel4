# CapRPC

A Linux laboratory for local RPC, scheduler-directed wakeups and cooperative CPU budget donation. It runs one client, a synchronous chain of **one to eight Linux server processes**, and optionally a busy competitor. All workers share one logical CPU. No kernel source patch is needed.

Try the unprivileged baseline first. Then use the [QEMU walkthrough](docs/qemu.md) to exercise the eBPF scheduler on **x86-64 Linux 6.18.x**. The [design notes](docs/design.md) explain ownership, accounting, concurrency, and where this prototype differs from a microkernel.

## Five minutes to a first measurement

On Linux, install a C11-capable GCC, glibc development headers, Linux UAPI headers, GNU Make and Python 3.10 or later. Run from the repository root.

```sh
make check
./build/caprpc --transport packet --samples 5000 --warmup 200
./build/caprpc --transport slot --samples 5000 --warmup 200
./build/caprpc --policy tracked --depth 2 --work-ns 5000 --samples 2000 --warmup 100
```

The last command runs A → B → C → B → A. Each server adds one to a 32-bit word. All 2,100 calls are checked. Look for `transfers=8400` and `returns=4200` in the JSON. The three `charged_ns` values sum to `spent_ns`. The number of timing samples excludes warmup. The ledger and scheduler counters include warmup.

For a reproducible comparison, run `make bench`. It starts five trials of each baseline in randomized order and saves a manifest, individual results, raw nanosecond samples and a CSV under `runs/`. [Read the supplied measurements](examples/README.md) for actual host results and caveats.

## Build the scheduler and guest

Install Clang with a BPF target and libbpf 1.5 or later, then follow [the guest instructions](docs/qemu.md) for dependencies and kernel configuration.

```sh
make check-scx
make guest
# With an existing compatible x86-64 guest kernel
make qemu KERNEL=/absolute/path/to/bzImage
```

The guest is a diskless Linux system with its own PID 1. It runs the test matrix, prints machine-readable results, then powers off. The host validates the log. To build a kernel from a clean Linux 6.18.x source directory use `make kernel LINUX=/absolute/path/to/linux-6.18.x` followed by `make qemu`. Use `ACCEL=kvm` when available. TCG is the default.

**Validation status.** The native binaries, nested IPC tests, callback simulation, benchmark matrix, eBPF compilation, libbpf object parsing and initramfs readback were exercised during packaging. The build environment had no bootable guest kernel, QEMU system emulator, kernel build tree or exposed sched_ext interface. Live verifier acceptance, dispatch behavior, module compilation and guest tests remain unverified. The runner refuses to label an ordinary fallback run as a successful scheduler trial.

## What each policy means

| `--policy` | Linux scheduling | Behavior |
|---|---|---|
| `fair` | Inherited ordinary policy | Minimal RPC control, no budget tracking |
| `tracked` | Inherited ordinary policy | Transfer the root context, measure CPU time and enforce ownership rules |
| `fifo` | Partial sched_ext | Use the local dispatch queue, record eligible wakes, add no preference |
| `head` | Partial sched_ext | Prefer a matching, one-shot offer subject to the probe credit bound |
| `shadow` | Partial sched_ext | Apply head preference and count cases where quota would deny it |
| `donate` | Partial sched_ext | Use shared **remaining** credit to gate preference and cap the requested slice |

The live policies use `build/caprpc-scx` in a disposable guest. The root is a **software scheduling context**. The sender stops spending before publishing, the recipient takes ownership upon acceptance, and nested replies restore the previous holder. Linux still charges each thread and cgroup normally. A preferred wakeup can be delayed. Exhausted credit removes the preference and ordinary CPU service continues. See [what the counters prove](docs/measurements.md).

## Experiments

```sh
# Save unsorted round trips. The file must not already exist.
./build/caprpc --policy tracked --depth 3 --raw build/samples.ns

# Run a busy peer on the same allowed CPU
python3 tools/bench.py --probe --depth 2 --work-ns 5000 --runs 5

# Count descriptors while 100 socket pairs are live
./build/objects packet 100

# Fault injection. Both commands should exit nonzero and emit no JSON.
./build/caprpc --policy tracked --kill-role 1
./build/caprpc --policy tracked --stall-role 1 --timeout-ms 100
```

`--cpu` defaults to the first CPU allowed by the current affinity mask. `--work-ns` burns thread CPU time at **each** server. `--depth` counts servers, excluding the client and probe. `--quota-us` defaults to 1,000, `--period-us` to 10,000 and `--slice-us` to 500. See `--help` for all options.

## Repository map

| Area | Start here |
|---|---|
| Process lifecycle, pinning, timeouts and cancellation | [main.c](src/main.c), [workers.c](src/workers.c) |
| Shared ledger and handover state machine | [context.c](src/context.c), [context.h](include/context.h) |
| eBPF dispatch, physical switch trace and admission | [caprpc.bpf.c](bpf/caprpc.bpf.c), [policy.h](include/policy.h), [loader.c](src/loader.c) |
| Results and benchmark tooling | [report.c](src/report.c), [bench.py](tools/bench.py), [objects.c](tools/objects.c) |
| Optional capability device | [device design](docs/device.md), [UAPI](include/caprpc_uapi.h), [module](kmod/caprpc.c) |
| Tests and VM orchestration | [tests](tests/), [guest launcher](qemu/init.c), [verification](qemu/verify.py) |

This is a prototype for trusted, cooperating processes. The optional device provides kernel-checked handles for a scalar RPC. It is experimental and should be tested in the disposable VM. The project does not install a Genode backend, enforce a hard real-time reservation or provide isolation equivalent to a microkernel.

Source is distributed under GPL-2.0-only. See [LICENSE](LICENSE).
