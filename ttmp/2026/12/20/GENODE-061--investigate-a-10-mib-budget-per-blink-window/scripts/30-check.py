#!/usr/bin/env python3
"""Check the GENODE-061 tables from tracked files only. Python 3 with Pillow."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from PIL import Image

here = Path(__file__).resolve().parent
out = here.parent / 'sources/startup'
if not __debug__:
    raise SystemExit('Run without -O for evidence checks')


def run(tool, *args):
    return subprocess.check_output([sys.executable, '-B', here/tool, *args], text=True)


def table(name, tool, *args):
    expected = (out/(name+'.txt')).read_text()
    text = run(tool, *args)
    assert expected == text, name + ' differs from the checked-in measurements'
    print('Checked', name)
    return text


def screenshot(name, point, filename):
    checkpoint = json.loads((out/(name+'.json')).read_text())['runs']['A1']
    group = 'fill' if point.startswith('rows') else 'cycle' if point.startswith('toggle') else 'checkpoints'
    checkpoint = checkpoint[group][point]
    with Image.open(out/'screenshots'/filename) as png:
        assert png.size == (1920,1080)
        rgb = png.convert('RGB')
        assert sha256(rgb.tobytes()).hexdigest() == checkpoint['screen']
        assert sha256(rgb.crop((970,56,1910,1070)).tobytes()).hexdigest() == checkpoint['interior']


# Each table specifies its series in display order. Replay rather than
# maintaining another copy of the recorded values or implementing a new join.
for group in ('first', 'script', 'mapping', 'heap', 'combined'):
    name = 'trials-' + group
    names = [row.split()[0] for row in (out/(name+'.txt')).read_text().splitlines()[1:]]
    assert names and len(names) == len(set(names))
    result = table(name, '26-results.py', 'trials', *names)
    assert all('4/4   interiors 4/4' in row for row in result.splitlines()[1:])
table('accounts', '26-results.py', 'profiles')
table('mapping', '28-detail.py', 'slotsapp', 'decommitapp', 'groupsapp', 'compact2', 'copyapp', 'slots')
table('pressure-v8', '29-assess.py', 'pressure', 'pressureapp', 'nativeleaf', 'minheap', 'nativefloor')
table('balances-v8', '29-assess.py', 'balance', 'pressureapp', 'nativeleaf', 'minheap', 'nativefloor')
table('internal', '29-assess.py', 'internal', 'kernelstore')
table('file-pool', '29-assess.py', 'fonts', 'filetasks', 'fonttasks')
screenshot('cleanlean', 'after', 'probe61A1after.png')
screenshot('cleanlean', 'zoom', 'probe61A1zoom.png')
print(table('clean', '29-assess.py', 'visual', 'cleanref', 'cleanlean', 'cleanlean2', 'cleanref2').rstrip())
table('growth', '29-assess.py', 'growth', 'original', 'combined6', 'tight6', 'realstock6', 'reallean6')
print(table('edit-six', '29-assess.py', 'edited', 'realstock6', 'reallean6').rstrip())
table('balance-fonts', '29-assess.py', 'balance', 'filetasks', 'fonttasks', 'filetiny', 'fonttiny')
table('balance-young', '29-assess.py', 'balance', 'fonttasks', 'youngone', 'youngtwo', 'fonttiny', 'tinyone', 'tinytwo')
table('young', '29-assess.py', 'young', 'fonttasks', 'youngone', 'youngtwo')
table('balance-floor', '29-assess.py', 'balance', 'minimal', 'floorone', 'liveone')
table('small-final', '29-assess.py', 'simple', 'emptystore', 'minimal', 'floorone', 'fonttiny', 'tinyone', 'tinytwo', 'liveone')
table('trials-finals', '26-results.py', 'trials', 'kernelstore', 'hushapp', 'middlelean', 'filetasks', 'fonttasks', 'youngone', 'youngtwo')
table('pressure', '29-assess.py', 'pressure', 'pressureapp', 'nativeleaf', 'sweep', 'sweepapp', 'minheap', 'nativefloor', 'hushapp', 'fontlite')
table('final-clean', '29-assess.py', 'visual', 'romclean', 'reduced', 'romref', 'romref2', 'reduced2')
table('filled', '29-assess.py', 'filled', 'reduced', 'reduced2')
table('filled-reference', '29-assess.py', 'filled', 'romref', 'romref2')
table('scroll', '33-scroll.py', 'romref', 'reduced')
table('growth-final', '29-assess.py', 'growth', 'original', 'combined6', 'tight6', 'realstock6', 'reallean6', 'romsix')
table('edited-final', '29-assess.py', 'edited', 'realstock6', 'reallean6', 'romsix')
for series in ('reduced', 'romref'):
    for length in ('10','100'):
        screenshot(series, 'rows'+length, series+'-'+length+'.png')
screenshot('reduced', 'after', 'reduced-after.png')
screenshot('reduced', 'zoom', 'reduced-zoom.png')
table('cycle', '29-assess.py', 'cycle', 'churnone', 'churnlist', 'purgefull')
table('stress-start', '29-assess.py', 'visual', 'wholelist', 'borderlist', 'churnone', 'churnlist', 'purgefull')
table('borders', '29-assess.py', 'filled', 'romref', 'wholelist', 'borderlist')
table('coverage', '33-scroll.py', 'romref', 'reduced', 'wholelist', 'borderlist')
table('scheduled', '29-assess.py', 'transition', 'activeone', 'visible')
table('schedule-start', '29-assess.py', 'visual', 'activeone', 'visible')
table('schedule-frames', '29-assess.py', 'filled', 'romref', 'visible')
table('schedule-six', '29-assess.py', 'edited', 'realstock6', 'romsix', 'activesix')
table('fixed-count', '29-assess.py', 'transition', 'churnone', 'churnlist', 'purgefull', 'activeone', 'visible')


def linkage(name):
    raw = (out/(name+'-linkage.txt')).read_text()
    files = json.loads((out/(name+'.json')).read_text())['files']
    assert raw.splitlines()[0].split()[2] == (out/(name+'.sha256')).read_text().split()[0]
    for path in ('bin/x86_64/blink_window/local/blink_window','raw/fleet/local/ui61.lib.so'):
        assert files[path] in raw
    rows = raw.split('name consumer:binding/kind:dynamic-relocations ...\n')[1].splitlines()
    names = {r.split()[0] for r in rows}
    direct = [r for r in rows if ' blink_window:' in r]
    assert len(names) == len(rows) == 290 and len(direct) == 251
    assert sum(' blink_window:GLOBAL/FUNC:' in r for r in direct) == 242
    assert sum(r.startswith('pthread_') for r in direct) == 42
    assert 'nss3.lib.so' not in raw
    print('Checked',name,'UI linkage inventory')


linkage('reduced')
linkage('normal')
table('default-visual', '29-assess.py', 'visual', 'romref', 'romref2', 'normal', 'normal2')
table('default-list', '29-assess.py', 'filled', 'romref', 'normal')
table('default-pixels', '33-scroll.py', 'romref', 'normal')
table('default-toggles', '29-assess.py', 'transition', 'normal')
table('default-six', '29-assess.py', 'edited', 'realstock6', 'activesix', 'normalsix')
table('default-growth', '29-assess.py', 'growth', 'realstock6', 'activesix', 'normalsix')
table('default-account', '29-assess.py', 'balance', 'normalprobe')
for mark in ('after', 'zoom', 'rows10', 'rows100', 'toggle1', 'toggle100'):
    screenshot('normal', mark, 'normal-'+mark.removeprefix('rows')+'.png')
print('Checked retained desktop screenshots')
