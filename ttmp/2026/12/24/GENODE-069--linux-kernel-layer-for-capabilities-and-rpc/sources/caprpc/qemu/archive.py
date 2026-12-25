#!/usr/bin/env python3
"""Build a small deterministic newc initramfs using the host's ELF runtime."""
import gzip
from pathlib import Path
import re
import stat
import subprocess
import sys


def collect():
    entries = {}
    def add(name, kind, data=b'', device=(0, 0)):
        while name.startswith("/"):
            name = name[1:]
        parent = str(Path(name).parent)
        if parent not in (".", "") and parent not in entries:
            add(parent, stat.S_IFDIR | 0o755)
        entries[name] = (kind, data, device)
    for name in ("dev", "proc", "sys", "tmp", "build", "run", "etc"):
        add(name, stat.S_IFDIR | 0o755)
    for name, dev in (("console", (5, 1)), ("null", (1, 3))):
        add("dev/" + name, stat.S_IFCHR | 0o600, device=dev)
    for name in ("build/init", "build/test", "build/caprpc-scx", "build/device", "build/objects"):
        add("init" if name == "build/init" else name,
            stat.S_IFREG | 0o755, Path(name).read_bytes())
        # Only run ldd on binaries built locally from these sources.
        info = subprocess.run(["ldd", name], capture_output=True, text=True)
        if info.returncode or "not found" in info.stdout:
            raise RuntimeError(info.stdout + info.stderr)
        for dep in re.findall(r'(?:^|\s)(/[^\s]+)\s+\(', info.stdout, re.M):
            add(dep, stat.S_IFREG | 0o755, Path(dep).read_bytes())
    for name in sys.argv[2:]:
        add(name, stat.S_IFREG | 0o644, Path(name).read_bytes())
    return entries


def write_archive(entries, dest):
    with gzip.GzipFile(dest, "wb", mtime=0, compresslevel=5) as out:
        def pad():
            out.write(b"\0" * (-out.tell() % 4))
        entries["TRAILER!!!"] = (0, b"", (0, 0))
        for ino, (name, (mode, data, device)) in enumerate(entries.items(), 1):
            path = name.encode() + b"\0"
            fields = (ino, mode, 0, 0, 2 if stat.S_ISDIR(mode) else 1,
                      0, len(data), 0, 0, *device, len(path), 0)
            out.write(b"070701" + b"".join(b"%08x" % v for v in fields))
            out.write(path)
            pad()
            out.write(data)
            pad()
        out.write(b"\0" * (-out.tell() % 512))


if __name__ == "__main__":
    entries = collect()
    write_archive(entries, sys.argv[1])
    print("initramfs:", " ".join(entries))
