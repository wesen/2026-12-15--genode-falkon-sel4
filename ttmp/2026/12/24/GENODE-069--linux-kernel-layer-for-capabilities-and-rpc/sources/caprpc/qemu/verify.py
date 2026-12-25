#!/usr/bin/env python3
"""Verify live effects, not just a successful guest exit."""
from pathlib import Path
import json
import sys


def require(condition, msg):
    if not condition:
        raise SystemExit("Guest check failed: " + msg)


def verify(log):
    cases = {}
    current = None
    require("CAPRPC_GUEST_PASS" in log and "CAPRPC_GUEST_FAIL" not in log,
            "missing clean completion")
    for line in log.splitlines():
        if line.startswith("CASE "):
            current = line.split()[1]
        if line.startswith('{"version"'):
            require(current and current not in cases, "unlabelled or duplicate output")
            cases[current] = json.loads(line)
    for name in ("packet","slot","nested","fifo","head","shadow","donate",
                 "empty","detach","recovered"):
        require(name in cases, "no " + name)
        r = cases[name]
        require(r["samples"] == 96 and r["max_ns"] >= r["p99_ns"], name+" samples")
        if r["policy"] != "fair":
            require(r["transfers"] == 2*r["depth"]*(r["samples"]+r["warmup"]),
                    name + " transfers")
            require(sum(p["charged_ns"] for p in r["roles"]) == r["spent_ns"],
                    name + " ledger")
        if name in ("fifo","head","shadow","donate","empty","detach"):
            require(all(p["runs"] for p in r["roles"]), name + " inactive task")
            require(r["candidates"] > 0, name + " no matching RPC wakeup")
            require(r["class_adjacent"] <= r["class_opportunities"], name + " counters")
    require("trace" in cases and cases["trace"]["switch_opportunities"] > 0 and
            cases["trace"]["switch_direct"] <= cases["trace"]["switch_opportunities"] and
            not cases["trace"]["trace_errors"], "physical switch trace")
    require(not cases["fifo"]["head"], "FIFO preferred a task")
    require(cases["head"]["head"] > 0, "no head placement")
    require(cases["shadow"]["head"] and cases["shadow"]["depleted"], "shadow not observed")
    require(cases["donate"]["capped"] and cases["donate"]["head"], "no capped dispatch")
    require(all(p["charged_ns"] for p in cases["donate"]["roles"] if p["role"] <= 2),
            "nested CPU costs missing")
    require(not cases["empty"]["head"] and cases["empty"]["depleted"],
            "zero budget still preferred")
    require(cases["detach"]["detached"] == 1, "detach not completed")
    require("stalled" not in cases and "dead" not in cases, "fault returned samples")
    if "CAPRPC_DEVICE_REQUESTED" in log:
        require("device" in cases and cases["device"]["transfers"] == 448,
                "missing module calls")
    return cases


if __name__ == "__main__":
    path = Path(sys.argv[1])
    cases = verify(path.read_text(errors="replace"))
    path.with_suffix(".json").write_text(json.dumps(cases,indent=2)+"\n")
    print("PASS: live scheduler, nested accounting, quota gating, detach and restart")
