#!/usr/bin/env python3
"""Build a temporary thin archive with tagged direct mmap imports. Run in build/blink/out."""
import sys
import subprocess
from pathlib import Path

out = Path(sys.argv[1]).resolve()
archive = Path("obj/third_party/blink/genode/libdocument.a")
imports = set()
with (out/"nm.log").open("w") as log, subprocess.Popen(
        ["nm","-A","-u",archive],text=True,stdout=subprocess.PIPE,stderr=log) as symbols:
    for line in symbols.stdout:
        if line.rstrip().endswith(" U mmap"):
            imports.add(Path(line.split(":")[1]).resolve())
    if symbols.wait():
        raise ValueError("nm failed, inspect nm.log")
for line in (out/"nm.log").read_text().splitlines():
    if not line.endswith(": no symbols"):
        raise ValueError(line)
members = []
for line in subprocess.check_output(["ar","t",archive],text=True).splitlines():
    path = Path(line).resolve()
    if path in imports:
        rel = path.relative_to(Path("obj").resolve())
        tag = {"v8":"v8", "base":"base", "skia":"skia"}.get(rel.parts[0],"other")
        if "partition_allocator" in rel.parts:
            tag = "pa"
        name = "probe_"+tag+"_mmap"
        copy = out / (str(len(members))+"-"+path.name)
        subprocess.run(["objcopy","--redefine-sym","mmap="+name,path,copy],check=True)
        print(tag, rel)
        path = copy
    members.append(str(path))
if not imports:
    raise ValueError("no mmap references found")
(out/"members").write_text("\n".join(members)+"\n")
subprocess.run(["ar","crsT",out/"libtagged.a","@"+str(out/"members")],check=True)
