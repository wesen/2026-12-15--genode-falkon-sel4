#!/usr/bin/env python3
"""Reaudit the reduced or corrected desktop with its real Fleet UI libc route.

Read-only. Run from the ticket with Python 3.11+, sgdisk, debugfs and readelf.
Require the recorded digest of this experiment's particular retained disk.
"""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import tempfile

here = Path(__file__).resolve().parent
older, = here.parents[1].glob('GENODE-062--*')
audit = runpy.run_path(str(older / 'scripts/01-dependencies.py'))
out = here.parent / 'sources'
records = out / 'startup'
UI, C, LD = [audit[k] for k in ('UI','C','LD')]
closure = audit['closure']


def modules_on(image, files):
    # For this experiment the worker and UI deliberately have different
    # providers under the label libc.lib.so. Follow just the UI graph.
    info = audit['output']('sgdisk','-i','3',image)
    first = int(next(line.split()[2] for line in info.splitlines() if line.startswith('First sector:')))
    assert first == 24576
    volume = f'{image}?offset={first*512}'
    read = audit['read_module']
    policy = read(volume, '/depot/lab/raw/manager/local/service.js')
    assert hashlib.sha256(policy).hexdigest() == files['raw/manager/local/service.js']
    route = b"ui?'parent | label: ui61.lib.so':'parent | label: worker_libc.lib.so'"
    assert policy.count(route) == 1
    print('Manager',route.decode())
    paths = dict(audit['PATHS'])
    paths[C] = '/depot/lab/raw/fleet/local/ui61.lib.so'
    modules = {}
    with tempfile.TemporaryDirectory(dir=out/'local') as tmp:
        todo = [UI]
        while todo:
            name = todo.pop()
            if name in modules:
                continue
            path = Path(tmp)/name
            if name == LD:
                path.write_bytes(audit['boot_loader'](volume))
            else:
                with path.open('wb') as stream:
                    read(volume, paths[name], stream)
                if name in (UI,C):
                    assert audit['digest'](path) == files[paths[name].removeprefix('/depot/lab/')]
            m = modules[name] = audit['Module'](path)
            todo.extend(m.needs)
    return modules


def report(series):
    base = out/'local'/series/'desktop.img'
    expected = (records/(series+'.sha256')).read_text().split()[0]
    assert audit['digest'](base) == expected
    print(series,'SHA256',expected)
    files = json.loads((records/(series+'.json')).read_text())['files']
    modules = modules_on(base, files)
    group = closure(modules, UI)
    assert group == set(modules)
    consumers = group - {C}
    exports = modules[C].exports
    hits = {k:set(modules[k].imports) & exports for k in consumers}
    names = set().union(*hits.values())
    print('UI closure',*sorted(group))
    print('Direct dependants of libc',*sorted(k for k in consumers if C in modules[k].needs))
    print('Remaining after deleting the direct libc edge',*sorted(closure(modules,UI,(UI,C))))
    print('ELF, undefined, libc overlap, pthread_ subset, with relocation, total relocations')
    for k in sorted(consumers):
        m = modules[k]
        print(k,len(m.imports),len(hits[k]),sum(s.startswith('pthread_') for s in hits[k]),
              len(hits[k] & m.relocs.keys()),sum(m.relocs[s] for s in hits[k]))
    print('Direct',len(hits[UI]),'indirect only',len(names-hits[UI]),'total',len(names))
    previous = (older/'sources/dependencies.txt').read_text().split('name consumer:binding/kind:dynamic-relocations ...\n')[1]
    original = {line.split()[0] for line in previous.splitlines() if line.strip()}
    old_ui = {line.split()[0] for line in previous.splitlines() if UI+':' in line}
    assert (len(original),len(old_ui)) == (324,251)
    for label, old, new in [('direct',old_ui,hits[UI]), ('whole graph',original,names)]:
        print(label, 'no longer matched', len(old-new), *sorted(old-new))
        print(label, 'newly matched', len(new-old), *sorted(new-old))
    print('A name may be exported by more than one library. A relocation is not a call count.')
    print('name consumer:binding/kind:dynamic-relocations ...')
    for n in sorted(names):
        print(n,*(f'{k}:{modules[k].imports[n]}:{modules[k].relocs[n]}'
                  for k in sorted(consumers) if n in hits[k]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('series',choices=['reduced','visible','normal'])
    if not __debug__:
        parser.error('use Python without -O to check image and module identity')
    report(parser.parse_args().series)
