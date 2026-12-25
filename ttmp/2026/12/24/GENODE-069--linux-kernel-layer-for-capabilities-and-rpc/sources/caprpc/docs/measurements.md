# Measuring the right thing

The experiment changes three mechanisms independently. First measure the IPC primitive. Then turn on accounting. Finally compare the sched_ext control with policies that change dispatch order. The [benchmark driver](../tools/bench.py) randomizes variant order within each trial and records the exact command, executable hashes, allowed CPUs, topology when visible, and an untimed copy of every elapsed sample.

## Matrix

```sh
make bench
python3 tools/bench.py --depth 2 --probe --work-ns 5000 --runs 5
# In an isolated, privileged 6.18 development VM after make scx
sudo python3 tools/bench.py --scx --probe --runs 5 --samples 200 --warmup 20
sudo python3 tools/bench.py --scx --probe --runs 5 --quota-us 0
```

Each invocation creates a new directory. Use `--out runs/my-test` to choose a fresh, nonexisting path. When using a loaded device, add `--device` to include both device controls. The default matrix runs `packet/fair`, `slot/fair` and `slot/tracked`. The `--scx` option adds all four kernel variants using the slot. Record the kernel configuration and virtualization settings alongside each experiment.

Start with these comparisons.

1. Compare `packet/fair` to `slot/fair` at the same depth. Both carry one word. The slot avoids packet processing but still wakes via a syscall.
2. Compare `slot/tracked` to `slot/fair` to quantify the cost of timestamps, the ledger and handover.
3. Compare `fifo` to `head` with a runnable probe. When no third worker competes, the default queue may already choose the peer.
4. Compare `shadow` to `donate` while varying quota. Zero quota provides a useful negative control. Shadow should still prefer some requests. Donate must add no preference at zero.
5. For a separate diagnostic run, add `--trace` to `build/caprpc-scx --policy head`. The raw tracepoint adds overhead. Keep it off in comparative timing runs.

## Reading a result

| Field | Interpretation |
|---|---|
| `samples`, `warmup`, `depth` | Number of measured calls, discarded initial samples and number of servers |
| `p50_ns` through `max_ns` | Nearest rank of sorted monotonic round trips. `p999_ns` is p99.9. |
| `rpc_per_s` | Completed measured calls divided by elapsed time across the measured loop |
| `spent_ns`, `overrun_ns` | Total application CPU charged to the root and excess above each window’s quota |
| `transfers`, `returns` | Accepted ownership transfers in both directions, and the subset returning to a parent |
| `windows`, `crossings` | Replenishment boundaries passed and charged intervals straddling a boundary |
| `cpu_gt_wall` | Intervals in which CPU samples exceeded measured wall length. Inspect clock quality before interpreting such results. |
| `candidates`, `head` | Distinct valid offers observed at wake, and added head requests. Head is a queue decision. |
| `depleted`, `credit_denials`, `expired` | Zero credit or old window, competitor protection, and expired hints |
| `capped` | Preferred slice requests shortened to fit remaining credit or time in the current window |
| `probe_progress`, `probe_gap_ns` | Iterations in the probe and its largest observed wall gap while polling. Neither is a starvation bound. |
| `roles` | Per-role PID, thread CPU time, root charge, callback counts, observed selected time, candidates and preferences |
| `clock_errors` | Unexpected callback pairing or clock order. Investigate nonzero counts before using selected time. |

The runner records raw samples in original order when `--raw FILE` is present. The output is one integer per line in nanoseconds. For nearest-rank p99, take item `ceil(0.99 × N)` in a one-based sorted list. With only 200 samples, two calls occupy the top 1%. Treat short guest runs as correctness checks. For performance, increase samples, repeat independently, inspect tail variation and report CPU cost alongside latency. The driver issues one request at a time. It does not measure open-loop overload or throughput under parallel callers.

## Did the peer actually run next?

`class_opportunities` counts matching wakeups followed by a non-runnable stop of their source. `class_adjacent` counts those followed by the target’s next sched_ext running callback. Normal fair-class tasks and interrupts can intervene. `preempted` counts runnable stops that cannot support the same inference.

The optional `--trace` program attaches to `sched_switch`. It examines the first physical switch on the test CPU after a matching wakeup, checking the source TID and requiring sleep state rather than a runnable preemption or exit. It then checks the next TID. Divide `switch_direct` by `switch_opportunities` only when the denominator is positive. Inspect `switch_excluded` and `trace_errors` as well. A zero denominator without `--trace` is expected. Same-CPU adjacency does not prove that Linux skipped its scheduler.

All counters except the latency samples and measured-loop elapsed time include startup or warmup as applicable. A single outstanding call allows one pending edge. No inference from this design transfers automatically to concurrent clients.

## Scaling object identities

```sh
for count in 1 100 1000 10000; do ./build/objects packet "$count"; done
# With the guest module loaded, up to 256 handles per table
for count in 1 100 256; do ./build/objects device "$count"; done
```

The program measures open descriptors in its own process and elapsed create and close time. A partial allocation reports the successful count and errno, then returns nonzero. Each packet object consumes a socket pair in this test. The device holds two file descriptions while using many local handles. This measures one resource cost, not kernel memory or the end-to-end cost of Genode object creation.
