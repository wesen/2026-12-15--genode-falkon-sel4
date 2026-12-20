#!/usr/bin/env python3
"""Extend GENODE-010's uu.ninja with the tested Linux compiler for V8 only.

Run from b61-stage/build/blink/out after the existing graph generator, with
no other Ninja writing to this build tree. --probe writes only a side file.
"""
from pathlib import Path
import argparse
import re

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('--probe', action='store_true')
args = cli.parse_args()
remote = Path('../../remote').resolve()
assert (remote/'host-matched').is_file()
dispatch = (remote/'linux-dispatch').resolve(strict=True)
tools = Path('host/toolchain.ninja').read_text()
rule = re.search(r'^rule host_cxx\n(?:  .*\n)+', tools, re.M)[0]
assert rule.count('/usr/bin/c++') == 1
extra = rule.replace('rule host_cxx', 'rule v8_host61_cxx').replace('/usr/bin/c++', str(dispatch))
# Give any other host compiler at most the same CPU concurrency as the
# original local -j5 run. The target rules still use the GENODE-010 graph.
tools = ('pool local61\n  depth = 5\n' + extra
         + tools.replace('rule host_cc\n','rule host_cc\n  pool = local61\n')
                .replace('rule host_cxx\n','rule host_cxx\n  pool = local61\n'))
# As in GENODE-010/graph.py, keep the commands for existing local objects.
# Ignore outputs that were written but never committed to Ninja's log.
folder = Path('uu/host61-probe' if args.probe else 'uu/host61')
folder.mkdir(parents=True, exist_ok=True)
frozen = folder / 'local-objects'
if not frozen.exists() or args.probe:
    names = set()
    for line in Path('.ninja_log').read_text().splitlines():
        fields = line.split('\t')
        if len(fields) < 5:
            continue
        obj = fields[3]
        if obj.startswith('host/obj/v8/') and obj.endswith('.o') and Path(obj).is_file():
            names.add(obj)
    frozen.write_text(''.join(name + '\n' for name in sorted(names)))
local = set(frozen.read_text().splitlines())
offloaded = set()


def choose(match):
    if match[1] in local:
        return match[0]
    offloaded.add(match[1])
    return 'build ' + match[1] + ': v8_host61_cxx '


def rewrite(match):
    source = Path(match[1])
    original = source.read_text()
    contents = re.sub(r'^build (host/obj/v8/\S+\.o): host_cxx ', choose, original, flags=re.M)
    if contents == original:
        return match[0]
    target = folder / source
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(contents)
    return 'subninja ' + str(target)


tools = re.sub(r'^subninja (host/obj/v8/\S+\.ninja)$', rewrite, tools, flags=re.M)
assert offloaded and offloaded.isdisjoint(local)
print('V8 Linux host C++ rules, frozen local', len(local), 'remote', len(offloaded))
(folder / 'tools.ninja').write_text(tools)
main = Path('uu.ninja').read_text()
assert main.count('subninja host/toolchain.ninja') == 1
graph = Path('uu-host61-probe.ninja' if args.probe else 'uu.ninja')
graph.write_text(main.replace('subninja host/toolchain.ninja', f'subninja {folder}/tools.ninja'))
