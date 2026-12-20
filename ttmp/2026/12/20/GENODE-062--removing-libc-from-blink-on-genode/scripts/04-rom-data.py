#!/usr/bin/python3
"""Read actual ROM payload sizes and try Chromium's own host pack reader.

Run from the Genode source root with Python 3.11+. No boot, build, or disk
modification. The zero padding below is a host simulation, not a remote read.
"""
from pathlib import Path
import re
import runpy
import sys

if not __debug__:
    raise SystemExit("Run without -O to execute the checks")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path("build/blink/tree/tools/grit").resolve()))
from grit.format.data_pack import ReadDataPackFromString

script = Path(__file__).resolve()
audit = runpy.run_path(str(script.with_name("01-dependencies.py")))
image = audit["IMAGE"]
assert audit["digest"](image) == audit["EXPECTED"]
part = audit["output"]("sgdisk", "-i", "3", image)
volume = f"{image}?offset={512 * int(re.search('First sector: ([0-9]+)', part)[1])}"
trace = (script.parents[1] / "sources/native-serial.txt").read_text()
lengths = dict(re.findall(r"(\w+)_mapping=(\d+)", trace))
print("asset  file-B  mapped-B  padding-B  first-zero-offset (-1 means none)")
for name, label in [
    ("role", "role"), ("html", "index.html"), ("icu", "icudtl.dat"),
    ("resources", "blink_resources.pak"), ("strings", "blink_strings_en-US.pak"),
]:
    package = "fleet" if name in ("role", "html") else "blink_window"
    data = audit["read_module"](volume, f"/depot/lab/raw/{package}/local/{label}")
    capacity = int(lengths[name])
    assert 0 < len(data) <= capacity
    print(label, len(data), capacity, capacity - len(data), data.find(b"\0"))
    if not label.endswith(".pak"):
        continue
    exact = ReadDataPackFromString(data)
    padded = ReadDataPackFromString(data.ljust(capacity, b"\0"))
    assert exact.resources == padded.resources
    assert exact.aliases == padded.aliases
    print("  GRIT version", exact.version, "resource IDs", len(exact.resources),
          "including", len(exact.aliases), "aliases, zero-padded resources identical")
