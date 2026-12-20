#!/usr/bin/python3
"""Audit the fixed GENODE-060 mem62 image without mounting or executing it.

From the GENODE-062 ticket run /usr/bin/python3 scripts/01-dependencies.py
and compare stdout with sources/dependencies.txt. Requires Python 3.11+,
GNU readelf, sgdisk and debugfs. Temporary ELFs are ticket-local.
"""
from collections import Counter
import gzip
import hashlib
from pathlib import Path
import re
import struct
import subprocess as sp
import tempfile


TICKET = Path(__file__).resolve().parents[1]
IMAGE, = TICKET.parents[1].glob("19/GENODE-060--*/sources/local/mem62.img")
EXPECTED = "81184f930de90890cd004b695d7b6ede6141bd9e933961d173bbe9651567b360"
BIN = "/depot/lab/bin/x86_64"
RAW = "/depot/lab/raw"
CP = "/depot/cproc/bin/x86_64"
UI, WORKER = "blink_window", "js_service"
C, LD = "libc.lib.so", "ld.lib.so"
PATHS = {
    UI: f"{BIN}/blink_window/local/blink_window",
    WORKER: f"{BIN}/js_service/local/js_service",
    C: f"{RAW}/fleet/local/worker_libc.lib.so",
    "libm.lib.so": f"{CP}/libc/2026-10-27-a/libm.lib.so",
}
for lib in ("expat", "stdcxx", "nss3", "vfs", "vfs_pipe", "vfs_jitterentropy",
            "vfs_xoroshiro", "vfs_lwip"):
    version = "2026-10-22" if lib.startswith("vfs") and lib != "vfs_pipe" else "2026-10-27"
    PATHS[lib + ".lib.so"] = f"{CP}/{lib}/{version}/{lib}.lib.so"


def output(*args):
    return sp.check_output(args, text=True)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_module(volume, path, sink=sp.PIPE):
    # No -w. debugfs cat may report a missing file on stderr with status 0.
    return sp.run(["debugfs", "-R", "cat " + path, volume], check=True,
                  stdout=sink, stderr=sp.PIPE).stdout


def boot_loader(volume):
    # Exact offsets in the hash-pinned x86_64 image. The outer ELF's last
    # PT_LOAD starts with the core ELF. Its RW segment holds module records,
    # its final read-only segment holds their contents. See Genode
    # tool/run/run generate_boot_modules_asm for the three .quad fields.
    raw = gzip.decompress(read_module(volume, "/boot/image-hw.elf.gz"))
    core = 0x3d000
    assert raw[core:core + 6] == b"\x7fELF\x02\x01"
    phoff, = struct.unpack_from("<Q", raw, core + 32)
    stride, count = struct.unpack_from("<HH", raw, core + 54)
    segments = []
    for i in range(count):
        kind, flags, offset, address, _, n, *_ = struct.unpack_from(
            "<IIQQQQQQ", raw, core + phoff + stride * i)
        if kind == 1:
            segments.append((address, address + n, core + offset))

    def locate(address, length):
        pos, = [offset + address - lo for lo, hi, offset in segments
                if lo <= address and address + length <= hi]
        return pos

    header = 0x16e1d8
    name, begin, length = struct.unpack_from("<QQQ", raw, header)
    pos = locate(name, len(LD) + 1)
    assert raw[pos:pos + len(LD) + 1] == LD.encode() + b"\0"
    start = locate(begin, length)
    print(f"{LD} /boot/image-hw.elf.gz decompressed header={header:#x} file={start:#x}")
    return raw[start:start + length]


class Module:
    def __init__(self, file):
        dynamic = output("readelf", "-Wd", file)
        self.needs = re.findall(r"\(NEEDED\).*?\[([^]]+)\]", dynamic)
        self.imports = {}
        self.exports = set()
        for line in output("readelf", "-W", "--dyn-syms", file).splitlines():
            f = line.split()
            if len(f) < 8 or not f[0][:-1].isdigit():
                continue
            _, _, _, kind, binding, vis, index, label = f[:8]
            if binding == "LOCAL" or vis in ("HIDDEN", "INTERNAL"):
                continue
            name = label.split("@")[0]
            if index == "UND":
                self.imports[name] = binding + "/" + kind
            else:
                self.exports.add(name)
        self.relocs = Counter()
        for line in output("readelf", "-WDr", file).splitlines():
            f = line.split()
            if len(f) >= 5 and f[2].startswith("R_X86_64_"):
                name = f[4].split("@")[0]
                if name in self.imports:
                    self.relocs[name] += 1
        self.writable = 0
        for line in output("readelf", "-Wl", file).splitlines():
            f = line.split()
            if f and f[0] == "LOAD" and "W" in "".join(f[6:-1]):
                # Include both edges of PT_LOAD rounded to the 4 KiB mapping unit.
                lo, size = int(f[2], 16), int(f[5], 16)
                self.writable += ((lo + size + 4095) // 4096 - lo // 4096) * 4096
        print(file.name, file.stat().st_size, digest(file), self.writable, *self.needs)


def closure(modules, root, skip=None):
    visited, todo = set(), [root]
    while todo:
        current = todo.pop()
        if current not in visited:
            visited.add(current)
            todo.extend(n for n in modules[current].needs if (current, n) != skip)
    return visited


def analyze(modules):
    ui = closure(modules, UI)
    print("\nUI closure", *sorted(ui))
    print("Worker closure", *sorted(closure(modules, WORKER)))
    print("Package plugins outside UI closure", *sorted(set(modules) - ui - {WORKER}))
    print("Delete ONLY blink_window -> libc", *sorted(closure(modules, UI, (UI, C))))
    print("Remaining edges to libc", *sorted(k for k in ui - {UI} if C in modules[k].needs))
    libc = modules[C].exports
    hits = {k: set(m.imports) & libc for k, m in modules.items()}
    print("\nname undefined libc-overlap pthread_* overlap-with-relocation relocation-count")
    for k, m in sorted(modules.items()):
        h = hits[k]
        print(k, len(m.imports), len(h), sum(n.startswith("pthread_") for n in h),
              len(h & m.relocs.keys()), sum(m.relocs[n] for n in h))
    print("\nDistinct imported names in UI closure matching routed libc exports")
    consumers = ui - {C}
    names = set().union(*(hits[k] for k in consumers))
    other_exports = set().union(*(modules[k].exports for k in consumers))
    print("all", len(names), "UI direct", len(hits[UI]), "indirect-only", len(names - hits[UI]))
    print("also defined elsewhere in UI closure", len(names & other_exports),
          *sorted(names & other_exports))
    print("direct-only", len(hits[UI] - set().union(*(hits[k] for k in consumers - {UI}))))
    for k in sorted(consumers):
        both = names & modules[k].exports
        if both:
            print("alternate definitions", k, *sorted(both))
    print("\nDropping one edge at a time, original binaries unchanged")
    print("DSO name-matches-from-survivors removed-modules lost-libc-names RW-span-removed")
    for dep in modules[UI].needs:
        survivors = closure(modules, UI, (UI, dep))
        dropped = ui - survivors
        refs = set().union(*(set(modules[k].imports) for k in survivors - {dep}))
        via = set().union(*(hits[k] for k in survivors - {C}))
        print(dep, len(refs & modules[dep].exports), ",".join(sorted(dropped)) or "-",
              len(names - via), sum(modules[k].writable for k in dropped))
    print("\nNames matched to libc by one consumer only")
    for k in sorted(consumers):
        print("only", k, *sorted(hits[k] - set().union(*(hits[j] for j in consumers - {k}))))
    print("\nUI imports grouped by possible defining module (name match, no binding simulation)")
    for k in sorted(ui - {UI}):
        group = set(modules[UI].imports) & modules[k].exports
        print(k, len(group), *(sorted(group) if k not in (C, LD, "stdcxx.lib.so") else []))
    missing = set(modules[UI].imports) - libc - other_exports
    print("unmatched", len(missing), *(n + ":" + modules[UI].imports[n] for n in sorted(missing)))
    print("\nname consumer:binding/kind:dynamic-relocations ...")
    for n in sorted(names):
        print(n, *(f"{k}:{modules[k].imports[n]}:{modules[k].relocs[n]}"
                   for k in sorted(consumers) if n in hits[k]))


def main():
    if not __debug__:
        raise SystemExit("Run without -O so image and module checks are active")
    if digest(IMAGE) != EXPECTED:
        raise SystemExit("This audit is for the retained mem62.img only")
    info = output("sgdisk", "-i", "3", IMAGE)
    first = int(re.search(r"First sector: (\d+)", info)[1])
    assert first == 24576
    volume = f"{IMAGE}?offset={first * 512}"
    print("mem62.img", EXPECTED, "partition 3 offset", first * 512)
    print(output("readelf", "--version").splitlines()[0])
    manager = read_module(volume, RAW + "/manager/local/service.js").decode()
    policy = manager[manager.index("function graph(entries)"):]
    policy = policy[:policy.index("component(false")]
    assert policy.index("parent | label: worker_libc.lib.so") < policy.index("if(ui){")
    print("Manager routing excerpt")
    for line in policy.splitlines():
        if any(x in line for x in ("binary ", "worker_libc", "if(ui){", "label: config")):
            print(line.strip())
    tmp = TICKET / "sources/local"
    tmp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        folder = Path(d)
        (folder / LD).write_bytes(boot_loader(volume))
        for name, path in PATHS.items():
            print(name, path)
            with (folder / name).open("wb") as f:
                read_module(volume, path, f)
        print("\nmodule bytes SHA256 writable-page-span DT_NEEDED...")
        modules = {k: Module(folder / k) for k in [LD, *PATHS]}
        analyze(modules)


if __name__ == "__main__":
    main()
