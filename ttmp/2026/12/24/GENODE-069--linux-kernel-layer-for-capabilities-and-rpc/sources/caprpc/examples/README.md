# Measurements included with the source

Two local experiments ran on a shared x86-64 Linux 6.18.64 environment using GCC 14.2, CPU 0 and ordinary scheduling. The host did not expose sched_ext, so this dataset cannot establish a direct-handoff or scheduler speedup. Each table entry is a median of five per-trial quantiles in microseconds. The trial order within each group was shuffled with seed 618.

| Experiment | Transport and policy | p50, µs | p99, µs |
|---|---|---:|---:|
| One server, no probe | packet / fair | 2.905 | 25.759 |
| One server, no probe | slot / fair | 1.923 | 12.619 |
| One server, no probe | slot / tracked | 2.814 | 23.926 |
| Two servers and a probe | packet / fair | 16.686 | 393.622 |
| Two servers and a probe | slot / fair | 14.722 | 436.867 |
| Two servers and a probe | slot / tracked | 16.384 | 1,264.643 |

The baseline used 2,000 warmup and 50,000 measured calls per trial. In this environment, bookkeeping added 891 ns to the typical slot round trip. The second experiment used 20 warmups, 200 measured calls and 5 µs of synthetic CPU service per server. Its p99 is based on very few observations. The workload changes along with contention, so compare within a group.

Reproduce from the repository root.

```sh
make
python3 tools/bench.py --runs 5 --out runs/final
python3 tools/bench.py --runs 5 --depth 2 --probe --work-ns 5000 --out runs/final-probe
python3 tests/examples.py
```

Each of [baseline](baseline/) and [contention](contention/) contains a manifest with the host identifier omitted, summary JSON, per-trial CSV, and `samples.jsonl.gz`. Each compressed line stores one trial with its original sample order and full metrics. The verification script recomputes the quantiles and checks the ledger totals.
