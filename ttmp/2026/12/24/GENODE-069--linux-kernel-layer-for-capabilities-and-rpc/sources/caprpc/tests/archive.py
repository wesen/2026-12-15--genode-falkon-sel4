#!/usr/bin/env python3
"""Read back the CPIO. Do not execute PID 1 on the host."""
from pathlib import Path
import gzip
import stat

p = gzip.decompress(Path("build/guest.cpio.gz").read_bytes())
files = {}
pos = 0
while True:
    assert p[pos:pos+6] == b"070701"
    h = [int(p[pos+6+i*8:pos+14+i*8],16) for i in range(13)]
    pos += 110
    name = p[pos:pos+h[11]-1].decode()
    pos = (pos+h[11]+3)&~3
    if name == "TRAILER!!!":
        break
    assert name not in files and not name.startswith("/") and ".." not in name
    files[name] = (h, p[pos:pos+h[6]])
    pos = (pos+h[6]+3)&~3
assert files["dev/console"][0][9:11] == [5,1]
assert stat.S_ISCHR(files["dev/console"][0][1])
for name in ("init","build/test","build/caprpc-scx","build/caprpc.bpf.o"):
    expected = Path(name if "/" in name else "build/init").read_bytes()
    assert files[name][1] == expected
    if not name.endswith(".o"):
        assert files[name][0][1] & 0o111
for dep in ("libc.so.6","libbpf.so.1","ld-linux-x86-64.so.2"):
    assert any(n.endswith("/"+dep) for n in files)
if "kmod/caprpc.ko" in files:
    assert files["kmod/caprpc.ko"][1]==Path("kmod/caprpc.ko").read_bytes()
print("PASS: initramfs verified",len(files),"entries")
