"""Resolve and link a one-off browser using only matching Genode ABI inputs."""
from compile import candidates, early, lab, legacy, root, snapshot
from collections import Counter
import argparse
import hashlib
from pathlib import Path
import shlex
import subprocess

args = argparse.ArgumentParser(description=__doc__)
args.add_argument("--plan", action="store_true")
opts = args.parse_args()

# The stock Headless target and the previous compiled browser must agree on
# an input before the diagnostic can use it. Exclude Qt's platform factories.
shell = legacy / "obj/headless/headless_shell.ninja"
edge, = (line for line in shell.read_text().splitlines() if ": link " in line)
stock = edge.partition("|")[0].split()[3:]
previous = {str(Path(p).relative_to(legacy))
            for kind in ("objects", "archives")
            for p in shlex.split((legacy / ("QtWebEngineCore_" + kind + ".rsp")).read_text())}
excluded = {"obj/headless/headless_shell/headless_shell_main.o",
            "obj/ui/ozone/platform/constructor_list.o",
            "obj/ui/ozone/platform/platform_list.o",
            "obj/content/browser/browser/browser_accessibility.o",
            "obj/content/browser/browser/browser_accessibility_manager.o",
            "obj/content/public/browser/browser_sources/browser_sources_jumbo_1.o"}
permitted = [p for p in stock if p in previous and p not in excluded]
assert all(p.startswith("obj/") and "qt" not in p.lower() and p.endswith((".o", ".a"))
           and ".." not in Path(p).parts for p in permitted)
unchanged = [legacy / p for p in permitted]
assert all(p.is_file() for p in unchanged)
print("Stock direct inputs",len(stock), "read-only inputs", Counter(p.suffix for p in unchanged),
      "absent",len(set(stock)-set(permitted)-excluded),flush=True)
print("Read-only files not counting thin archive members",
      sum(p.stat().st_size for p in unchanged), "bytes",flush=True)
extra = early / "extras.list"
sources = candidates() + (extra.read_text().splitlines() if extra.is_file() else [])
own = [early/"obj"/(name+".o") for name in sources]
assert len(set(own)) == len(own)
# GENODE-006's aligned-allocation experiment rebuilt page_allocator.cc
# with the captured flags. Resolve its definition before liballocator_core.a.
allocation = root / "build/blink-link/allocation"
allocator = allocation / "earlier.o"
old_flags = shlex.split((allocation / "earlier.cmd").read_text())
assert "-DTOOLKIT_QT" in old_flags and "-D__GENODE__" in old_flags
assert old_flags[-1].endswith("/allocator_core/page_allocator.o")
assert old_flags[-1] not in permitted
assert any(p.endswith("/liballocator_core.a") for p in permitted)
allocation_symbol = ("partition_alloc::internal::SystemAllocPagesInternal(unsigned long, unsigned long, "
                     "partition_alloc::PageAccessibilityConfiguration, partition_alloc::PageTag, int)")
def check_alignment(path):
    code = subprocess.check_output(["objdump", "-d", "-C", "--disassemble=" + allocation_symbol,
                                    path], text=True)
    # Genode MAP_ALIGNED(29) | MAP_PRIVATE | MAP_ANONYMOUS in this x86-64 build.
    line, = [line for line in code.splitlines() if "0x1d001002" in line]
    print("Allocator", path.name, line, flush=True)
check_alignment(allocator)
print("First object", allocator, hashlib.sha256(allocator.read_bytes()).hexdigest(), flush=True)
missing = [str(p.relative_to(early)) for p in own if not p.is_file() or p.stat().st_size == 0]
print("Private object count",len(own),"missing",len(missing),flush=True)
if opts.plan:
    raise SystemExit()
if missing:
    raise RuntimeError("Missing early-browser objects: " + ", ".join(missing))
# This compiler driver passes the response file to GNU ld directly. The
# enclosing Genode prg.mk already supplies the --start-group/--end-group.
rsp = early / "browser.rsp"
rsp.write_text("".join(shlex.quote(str(p))+"\n" for p in [allocator] + own + unchanged))
print("Response file",rsp.stat().st_size,"bytes",flush=True)
cross = root / "build/utils/usr/local/genode/tool/25.05/bin/genode-x86-"
app = snapshot / "repos/gems/experiments/web_browser"
depot = early / "browser-depot"
subprocess.run([app / "publisher", depot], check=True)
build = depot / "lab/bin/x86_64/web_browser/local.build"
link = "-Wl,--no-whole-archive -Wl,-S -Wl,--no-keep-memory -Wl,--gc-sections -Wl,@"+str(rsp)
make = ["make","-j1","CROSS_DEV_PREFIX="+str(cross),
        "BROWSER_ARCHIVE="+str(rsp),"EXT_OBJECTS="+link]
if (build/"Makefile").is_file():
    make += ["-C",build]
else:
    make += ["-f","tool/depot/mk/build_bin_archive","web_browser/local",
             "USER=lab","SPEC=x86_64","DEPOT_DIR="+str(depot),"KEEP_BUILD_DIR=1"]
subprocess.run(make, check=True)
check_alignment(build / "app/web_browser/web_browser")
binary = build / "bin/web_browser"
dynamic = subprocess.check_output(["readelf","-d",binary], text=True)
print("Linked browser size",binary.stat().st_size,flush=True)
for line in dynamic.splitlines():
    if "NEEDED" in line:
        print(line)
        assert "qt" not in line.lower()
subprocess.run([app / "stage", early, binary, depot], check=True)
