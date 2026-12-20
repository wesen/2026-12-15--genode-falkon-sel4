#!/usr/bin/python3
"""Check the committed evidence and compare startup stages. No disk or guest needed."""
from pathlib import Path
import json
import re

ticket = Path(__file__).resolve().parents[1]
src = ticket / "sources"
other, = ticket.parent.glob("GENODE-061--*")
if not __debug__:
    raise SystemExit("Run without -O to execute the checks")


def read(name):
    return (src / name).read_text()


def audit():
    text = read("dependencies.txt")
    rows = text.split("\nname consumer:binding/kind:dynamic-relocations ...\n")[1].splitlines()
    symbols = {}
    for row in rows:
        name, *uses = row.split()
        assert name not in symbols
        symbols[name] = {u.split(":")[0]: int(u.split(":")[2]) for u in uses}
    direct = {k: v["blink_window"] for k, v in symbols.items() if "blink_window" in v}
    pthread = [k for k in direct if k.startswith("pthread_")]
    assert (len(direct), sum(direct.values()), len(pthread)) == (251, 271, 42)
    assert len(symbols) - len(direct) == 73
    assert all(n > 0 for n in direct.values())
    nss = sum(list(v) == ["nss3.lib.so"] for v in symbols.values())
    assert nss == 34
    assert "nss3.lib.so 0 nss3.lib.so 34 319488" in text.splitlines()
    assert "nss3.lib.so 0" in text.splitlines()
    a = text.split("\nUI closure ")[1].splitlines()[0]
    b = text.split("\nDelete ONLY blink_window -> libc ")[1].splitlines()[0]
    assert len(a.split()) == 8 and a == b
    print("Direct libc name matches", len(direct), "pthread", len(pthread),
          "dynamic relocations", sum(direct.values()))
    print("Indirect-only names", len(symbols) - len(direct), "combined", len(symbols),
          "NSS-only", nss)
    print("UI objects after deleting only the direct libc edge", len(b.split()))


def native():
    records = json.loads(read("native-series.json"))
    assert records["options"]["cases"] == ["A1"]
    assert records["files"]["raw/fleet/local/native62"] == read("probe.txt").splitlines()[-1].split()[0]
    assert re.findall(r"NEEDED.*?\[(.*?)\]", read("probe.txt")) == ["ld.lib.so"]
    trace = read("native-serial.txt")
    stage = re.findall(r"NATIVE62 stage=(\w+) used=(\d+) caps=(\d+)", trace)
    assert [s for s, _, _ in stage] == ["loaded", "ctors", "mapped", "callback"]
    print("Native control", " ".join(f"{s}={b}B/{c}caps" for s, b, c in stage))
    child = read("native.report").split("+ child")[1]
    assert "tasks_ui | binary: native62" in child
    ram, caps = re.findall(r"used: (\d+)K?", child)
    assert (int(ram) * 1024, int(caps)) == tuple(map(int, stage[-1][1:]))
    print("Parent observation", ram + "KiB", caps + "caps")
    print("role_bytes=" + trace.split("NATIVE62 role_bytes=")[1].splitlines()[0])


def packs():
    lengths = dict(re.findall(r"(\w+)_mapping=(\d+)", read("native-serial.txt")))
    names = {"role": "role", "index.html": "html", "icudtl.dat": "icu",
             "blink_resources.pak": "resources", "blink_strings_en-US.pak": "strings"}
    checked = {}
    data = read("rom-data.txt")
    for line in data.splitlines()[1:]:
        if line.startswith("  GRIT"):
            continue
        name, n, extent, pad, first = line.split()
        assert name not in checked
        assert int(extent) == int(lengths[names[name]]) == int(n) + int(pad)
        assert int(first) == (-1 if name in ("role", "index.html") else 1)
        checked[name] = int(n)
    assert checked.keys() == names.keys()
    assert checked["role"] == int(re.search(r"role_bytes=(\d+)", read("native-serial.txt"))[1])
    counts = re.findall(r"GRIT version 5 resource IDs (\d+) including (\d+) aliases", data)
    assert counts == [("42", "0"), ("173", "10")]
    assert data.count("zero-padded resources identical") == len(counts)
    print("ROM extents agree with serial", len(checked), "pack payload bytes",
          checked["blink_resources.pak"], checked["blink_strings_en-US.pak"])


def startup():
    print("Instrumented Blink startup from GENODE-061, used bytes and stage deltas")
    for name, key in [("entry", "Hempty"), ("entryapp", "A1")]:
        data = json.loads((other / "sources/startup" / (name + ".json")).read_text())
        assert data["options"]["probe_libc"]
        run = data["runs"][key]
        if key == "A1":
            assert run["inputs"] == json.loads(read("native-inputs.json"))
        trace = "\n".join(run["trace"])
        rows = re.findall(r"^PD61 stage=(\w+) used=(\d+) caps=(\d+)", trace, re.M)
        assert [s for s, _, _ in rows] == ["loaded", "libc", "ctors"]
        a, b, c = (int(ram) for _, ram, _ in rows)
        sizes = re.findall(r"^THREAD61 requested=(\d+)", trace, re.M)
        print(key, "loaded", a, "libc", b, "ctors", c, "libc delta", b-a,
              "ctors delta", c-b, "stack requests", *sizes)


audit()
native()
packs()
startup()
