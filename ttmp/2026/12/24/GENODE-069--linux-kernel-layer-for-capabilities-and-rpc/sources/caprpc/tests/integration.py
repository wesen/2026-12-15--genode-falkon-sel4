#!/usr/bin/env python3
"""Black-box tests. Run from the repository root. No BPF privileges required."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import math

EXE = os.environ.get("CAPRPC", "build/caprpc")


def run(*args, fail=False):
    result = subprocess.run([EXE, *map(str, args)], capture_output=True,
                            text=True, timeout=12)
    if fail:
        assert result.returncode > 0 and not result.stdout, result
        return result.stderr
    assert not result.returncode, result
    return json.loads(result.stdout)


for transport in ("slot", "packet"):
    for depth in (1, 2, 8):
        for mode in ("fair", "tracked"):
            with tempfile.TemporaryDirectory(dir="build") as d:
                dest = Path(d) / "raw.ns"
                r = run("--transport", transport, "--depth", depth,
                        "--samples", 217, "--warmup", 7, "--policy", mode,
                        "--raw", dest, "--work-ns", 1000, "--quota-us", 0)
                x = sorted(map(int, dest.read_text().splitlines()))
                assert len(x) == 217 and len(r["roles"]) == 1 + depth
                for p in (50, 95, 99):
                    assert x[math.ceil(len(x)*p/100)-1] == r[f"p{p}_ns"]
                assert r["max_ns"] == x[-1]
                assert r["transfers"] == (224*2*depth if mode=="tracked" else 0)
                assert r["overrun_ns"] == r["spent_ns"]
                assert sum(m["charged_ns"] for m in r["roles"]) == r["spent_ns"]
                if mode == "tracked":
                    assert all(m["charged_ns"] > 0 for m in r["roles"])
                    assert r["spent_ns"] >= 224*depth*1000
    opts = ("--policy", "tracked", "--transport", transport, "--depth", 2,
            "--samples", 8, "--warmup", 0, "--run-seconds", 3)
    assert run(*opts, "--kill-role", 2, fail=True)
    assert "deadline" in run(*opts, "--stall-role", 1, "--timeout-ms", 50, fail=True)
    run(*opts)  # clean restart
r = run("--policy", "tracked", "--samples", 500, "--warmup", 100,
        "--work-ns", 10000, "--probe", "--period-us", 100, "--quota-us", 50)
assert r["windows"] > 0 and r["probe_progress"] and not r["roles"][-1]["charged_ns"]
for args in [("--samples",0),("--policy","fake"),("--depth",9),("--detach",),
             ("--quota-us",101,"--period-us",100),("--cpu",100000)]:
    run(*args, fail=True)
print("PASS: two transports, depths 1/2/8, CPU charges, quantiles, contention, faults")
