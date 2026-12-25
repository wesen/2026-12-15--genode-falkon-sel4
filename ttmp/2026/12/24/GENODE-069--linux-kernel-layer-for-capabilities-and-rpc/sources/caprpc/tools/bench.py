#!/usr/bin/env python3
"""Randomized paired trials. No implicit privilege escalation or policy fallback."""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import statistics as stats
import subprocess
import sys
import time


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scx", action="store_true", help="include live kernel policies")
    p.add_argument("--probe", action="store_true", help="keep one competitor runnable")
    p.add_argument("--device", action="store_true", help="include optional /dev/caprpc")
    p.add_argument("--out", type=Path)
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--samples", type=int)
    p.add_argument("--warmup", type=int)
    p.add_argument("--cpu", type=int, default=min(os.sched_getaffinity(0)))
    p.add_argument("--depth", type=int, default=1)
    p.add_argument("--work-ns", type=int, default=0)
    p.add_argument("--seed", type=int, default=618)
    p.add_argument("--quota-us", type=int, default=1000)
    p.add_argument("--period-us", type=int, default=10000)
    p.add_argument("--slice-us", type=int, default=500)
    a = p.parse_args()
    if a.runs < 1:
        p.error("runs must be positive")
    if a.samples is None:
        a.samples = 200 if a.probe else 50000
    if a.warmup is None:
        a.warmup = 20 if a.probe else 2000
    exe = Path("build/caprpc-scx" if a.scx else "build/caprpc")
    rng = random.Random(a.seed)
    root = a.out or Path("runs") / dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    root.mkdir(parents=True, exist_ok=False)
    files = [exe] + ([Path("build/caprpc.bpf.o")] if a.scx else [])
    manifest = {
        "args": vars(a), "platform": list(platform.uname()),
        "cpu_affinity": sorted(os.sched_getaffinity(0)), "argv": sys.argv,
        "sha256": {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
        "clock": "monotonic", "time_ns": time.time_ns(),
    }
    for key in ("topology/thread_siblings_list", "cpufreq/scaling_governor"):
        path = Path(f"/sys/devices/system/cpu/cpu{a.cpu}") / key
        manifest[key] = path.read_text().strip() if path.exists() else None
    (root/"manifest.json").write_text(json.dumps(manifest,indent=2,default=str)+"\n")
    variants = [("packet","fair"),("slot","fair"),("slot","tracked")]
    if a.device:
        variants += [("device","fair"), ("device","tracked")]
    if a.scx:
        variants += [("slot", pol) for pol in ("fifo","head","shadow","donate")]
    rows = []
    print("output:", root, flush=True)
    for trial in range(a.runs):
        order = variants[:]
        rng.shuffle(order)
        for j,(transport,policy) in enumerate(order):
            stem = root / f"{trial:02d}-{j:02d}-{transport}-{policy}"
            cmd = [str(exe), "--transport", transport, "--policy", policy,
                   "--raw", str(stem)+".ns"]
            for k in ("samples","warmup","cpu","depth","work_ns","quota_us","period_us","slice_us"):
                cmd.extend(["--"+k.replace("_","-"), str(getattr(a,k))])
            if a.probe:
                cmd.append("--probe")
            r = subprocess.run(cmd, capture_output=True, text=True)
            (Path(str(stem)+".log")).write_text(json.dumps(cmd)+"\n"+r.stderr)
            if r.returncode:
                raise SystemExit(f"{stem} failed ({r.returncode})\n{r.stderr}")
            data = json.loads(r.stdout)
            Path(str(stem)+".json").write_text(r.stdout)
            data.pop("roles")
            rows.append({"trial":trial, "order":j, **data})
    with (root/"results.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    summary = []
    print("Medians across independently started trials (ns)")
    for t,p in variants:
        cases = [r for r in rows if r["transport"]==t and r["policy"]==p]
        row = {"transport":t, "policy":p}
        for k in ("p50_ns","p95_ns","p99_ns","p999_ns","max_ns",
                  "rpc_per_s","probe_gap_ns","candidates","head","depleted"):
            row[k] = stats.median(c[k] for c in cases)
        summary.append(row)
        print(f"{t:8} {p:8}  p50={row['p50_ns']:8g}  p99={row['p99_ns']:8g}"
              f"  front={row['head']:g}  probe_gap={row['probe_gap_ns']:g}")
    (root/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")


if __name__ == "__main__":
    main()
