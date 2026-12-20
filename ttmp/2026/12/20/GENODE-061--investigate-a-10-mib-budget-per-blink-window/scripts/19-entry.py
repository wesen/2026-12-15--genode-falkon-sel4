#!/usr/bin/env python3
"""Compare the two GENODE-061/062 entry observations with writable ELF extents."""
import json
from pathlib import Path
import re

here = Path(__file__).resolve().parents[1]
peer, = here.parent.glob('GENODE-062--*')
src = here / 'sources'
probe = peer / 'sources'
page = 4096  # x86-64 base-hw image. Verified against LOAD alignment below.


def span(record):
    # All LOADs in these two ELF listings are page-aligned.
    rw, = [s.split() for s in record.splitlines()
           if s.lstrip().startswith('LOAD ') and 'RW' in s.split()]
    assert int(rw[2], 16) % page == 0 and int(rw[-1], 16) == page
    return (int(rw[5], 16) + page - 1) // page * page


def audit():
    if not __debug__:
        raise SystemExit('Run without -O for evidence checks')
    native = (probe / 'probe.txt').read_text()
    native_files = json.loads((probe / 'native-series.json').read_text())['files']
    assert native.splitlines()[-1].split()[0] == native_files['raw/fleet/local/native62']
    assert re.findall(r'NEEDED.*?\[(.*?)\]', native) == ['ld.lib.so']
    native_entry = int(re.search(r'NATIVE62 stage=loaded used=(\d+)',
                                 (probe / 'native-serial.txt').read_text())[1])
    blink = json.loads((src / 'startup/entryapp.json').read_text())
    app = blink['runs']['A1']
    assert app['inputs'] == json.loads((probe / 'native-inputs.json').read_text())
    entry, = [s for s in app['trace'] if s.startswith('PD61 stage=loaded ')]
    blink_entry = int(re.search(r'used=(\d+)', entry)[1])

    # The baseline module list comes from the dependency closure in GENODE-062.
    # Cross-check the image, then substitute the actual instrumented libc.
    deps = (probe / 'dependencies.txt').read_text()
    files = (src / 'image.txt').read_text()
    assert deps.splitlines()[0].split()[1] == files.splitlines()[1].split()[1]
    members = deps.split('\nUI closure ')[1].splitlines()[0].split()
    table = deps.split('\nmodule bytes SHA256 writable-page-span DT_NEEDED...\n')[1].split('\n\n')[0]
    rows = {r.split()[0]: r.split() for r in table.splitlines()}
    members.remove('ld.lib.so')  # Same loader image for both, no attribution of its private cost.
    writable = {}
    for name in members:
        _, _, digest, size, *_ = rows[name]
        assert digest in files
        writable[name] = int(size)
    libc = (src / 'startup/probe-libc.txt').read_text()
    assert blink['files'] == {'raw/fleet/local/worker_libc.lib.so': libc.splitlines()[0]}
    assert set(re.findall(r'NEEDED.*?\[(.*?)\]', libc)) == set(rows['libc.lib.so'][4:])
    writable['libc.lib.so'] = span(libc)
    for name, n in writable.items():
        print(f'{name:20} {n:8d} B {n//1024:5d} KiB')
    print(f'{"native62":20} {span(native):8d} B {span(native)//1024:5d} KiB')
    observed = blink_entry - native_entry
    modeled = sum(writable.values()) - span(native)
    print('Entry difference in bytes', blink_entry, '-', native_entry, '=', observed)
    print('Writable extent difference', sum(writable.values()), '-', span(native), '=', modeled)
    print(f'Extent difference / entry difference {modeled / observed:.2%}')
    print('Unassigned difference', observed - modeled, 'B')
    print('Only the entry measurements are direct PD observations. The extent comparison is a model.')


if __name__ == '__main__':
    audit()
