#!/usr/bin/env python3
"""Show which components use the memory files of core, and how many objects core serves.

usage: 18-owners.py [RUN-DIRECTORY] (default: $RUN of 07-desktop.sh, or the current directory)
"""
import collections, os, re, sys
from pathlib import Path

run = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('RUN', '.')).resolve()
names = {}
for p in Path('/proc').glob('[0-9]*'):
    try:
        if (p / 'cwd').resolve() == run:
            names[p] = (p / 'cmdline').read_bytes().replace(b'\0', b' ').decode().strip().replace('[Genode] init -> ', '')
    except OSError:
        pass
core = next(p for p, n in names.items() if n == './core')
files, roms, sockets = {}, 0, 0
served = 0
for fd in (core / 'fd').iterdir():
    try: # short-lived descriptors vanish while we look at them
        target = os.readlink(fd)
        if target.startswith('/memfd:'):
            info = fd.stat(); files[info.st_ino] = info.st_size
        elif target.startswith('/'): roms += 1
        elif target.startswith('socket'): sockets += 1
        elif 'eventpoll' in target: served += (core / 'fdinfo' / fd.name).read_text().count('tfd:')
    except FileNotFoundError:
        pass
print(f'memory files {len(files)}, program and ROM files {roms}, sockets {sockets}, objects served {served}')

users = collections.defaultdict(set)
for p, name in names.items():
    for line in (p / 'maps').read_text().splitlines():
        inode = int(line.split()[4])
        if inode in files: users[inode].add(name)
by_owner = collections.defaultdict(collections.Counter)
for inode, size in files.items():
    who = users.get(inode, set())
    others = who - {'./core'}
    owner = ('nobody maps it' if not who else 'core only' if not others
             else next(iter(others)) if len(others) == 1 else 'shared by several')
    by_owner[owner][size] += 1
for owner, sizes in sorted(by_owner.items(), key=lambda x: -sum(x[1].values())):
    top = ', '.join(f'{n}x{s // 1024}K' for s, n in sizes.most_common(6))
    print(f'{sum(sizes.values()):5} {owner:28} {top}')
