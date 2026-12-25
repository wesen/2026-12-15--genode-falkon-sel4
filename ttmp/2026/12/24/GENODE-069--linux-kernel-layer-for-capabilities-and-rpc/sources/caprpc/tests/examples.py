#!/usr/bin/env python3
"""Recalculate every packaged quantile, check ledger conservation and summaries."""
import gzip
import json
from pathlib import Path
import statistics

for dataset in ("baseline","contention"):
    p = Path("examples") / dataset
    with gzip.open(p/"samples.jsonl.gz","rt") as f:
        trials = [json.loads(line) for line in f]
    assert len(trials)==15
    for t in trials:
        m=t["metrics"]
        a=sorted(t["ns"])
        assert len(a)==m["samples"] and a[-1]==m["max_ns"]
        for k,permille in (("p50_ns",500),("p95_ns",950),("p99_ns",990),("p999_ns",999)):
            assert m[k]==a[(len(a)*permille+999)//1000-1]
        assert m["spent_ns"]==sum(i["charged_ns"] for i in m["roles"])
    for s in json.loads((p/"summary.json").read_text()):
        rows = [t["metrics"] for t in trials if all(
            t["metrics"][k]==s[k] for k in ("transport","policy"))]
        assert len(rows)==5
        for k,v in s.items():
            if k not in ("transport","policy"):
                assert statistics.median(r[k] for r in rows)==v
    print("PASS:",dataset,len(trials),"runs")
