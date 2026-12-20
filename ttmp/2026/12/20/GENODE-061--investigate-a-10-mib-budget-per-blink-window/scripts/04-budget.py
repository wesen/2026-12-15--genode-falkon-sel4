#!/usr/bin/env python3
"""Reproduce the published accounting from compact tracked evidence. Use Python without -O."""
import hashlib
import json
from pathlib import Path
import re
import sys
from statistics import mean

ticket = Path(__file__).resolve().parents[1]
month = ticket.parents[1]
out = ticket / 'sources'
sys.path.insert(0, str(next(month.glob('17/GENODE-010--*/scripts/10-serial'))))
from fleet_db import children

MiB = 1 << 20
target = 10 * MiB


def pages(n):
    return ((n + 4095) // 4096) * 4096  # deployed ELF alignment


def elf():
    sizes = {}
    for line in (out / 'image.txt').read_text().splitlines():
        if line.startswith('/depot/'):
            name = Path(line.split()[0]).name
        if line.lstrip().startswith('LOAD'):
            cols = line.split()
            assert cols[-2:] == ['RW', '0x1000'] and name not in sizes
            sizes[name] = pages(int(cols[5], 16))
    assert len(sizes) == 7
    return sizes


def history():
    path = next(month.glob('19/GENODE-060--*/sources/memory'))
    for tag in ['p62a', 'p62b', 'm62a', 'm62b']:
        records = list(children((path / (tag + '.report')).read_text()))
        ui = [r for r in records if r[0].endswith('_ui')]
        assert len(ui) == 4
        print(tag, 'views %.3f workers %.3f UI caps %d' % (
            sum(r[4] for r in ui) / MiB, sum(r[4] for r in records if r not in ui) / MiB,
            sum(r[5] for r in ui)))
    old = json.loads(next(month.glob('19/GENODE-059--*/sources/ui-libc.json')).read_text())
    t = old['runs']['slab59a']['samples']['full']['tasks_ui']
    w = t['window']
    assert t['pd'] == w['self_pd'] and w['jem'] is None
    print('slab59a Tasks bytes', json.dumps(w, sort_keys=True))
    print('Old illustrative remainder using 800x768 and current ELF sizes: %.3f MiB' %
          ((t['pd'] - w['pa'] - w['anon'] - w['code'] - 800 * 768 * 4 - sum(elf().values())) / MiB))


def value(sample):
    records = {r[0]: r[1:] for r in children(sample['report'])}
    assert set(records) == {'tasks_ui', 'tasks'}
    ui, worker = records['tasks_ui'], records['tasks']
    assert ui[0] == 'blink_window' and worker[0] == 'js_service'
    quota = int(re.search(r'quota: *(\d+) +\| used:', sample['report']).group(1))
    assert sample['report'].splitlines()[1].startswith('+ child tasks_ui ')
    return ui[3], ui[4], worker[3], quota, ui[1:3], worker[1:3]


def check(item):
    tag, steps = item['id'], item['samples']
    trace = '\n'.join(item['trace'])
    assert 'blink starting studio 800x768' in trace
    assert 'PRESENT frame=1' in trace
    sizes = re.findall(r'blink resized (\d+)x(\d+)', trace)
    assert sizes[0] == ('952', '1023')
    for i in (0, 1):
        if tag[0] in 'CD':
            assert f'PROBE61 generation={i} rows={i}' in trace
        else:
            assert re.search(r'Studio view tasks .* generation=' + str(i) + r'\b', trace)
    first_pa = int(re.search(r'PA backing_kib=(\d+)', trace).group(1)) * 1024
    code = int(re.search(r'CODE_BACKED (\d+)', trace).group(1))
    initial = value(steps['before'])
    print(tag, 'frame1 PA %.3f code %.3f' % (first_pa / MiB, code / MiB))
    for stage, sample in steps.items():
        screen = out / 'screenshots' / (tag + '-' + stage + '.png')
        if tag.endswith('1') or tag == 'A3':
            assert hashlib.sha256(screen.read_bytes()).hexdigest() == sample['screen_sha256']
        rec = value(sample)
        assert rec[4:] == initial[4:] and item['difference']['changed_bounds_in_region']
        print('  %-7s %d B %.3f MiB %d caps worker %.3f MiB quota %d B' %
              (stage, rec[0], rec[0] / MiB, rec[1], rec[2] / MiB, rec[3]))
    if 'zoom' in steps:
        assert sizes == [('952', '1023'), ('1918', '1031'), ('952', '1023')]
        raster = [pages(int(w) * int(h) * 4) for w, h in sizes]
        print('  geometry', sizes, 'expected raster delta', raster[1] - raster[0])
        for stage in ('zoom', 'restore'):
            ref, rec = value(steps['after']), value(steps[stage])
            expected = 4 * (1918 * 1031 - 952 * 1023)
            assert ref[3] - rec[3] == expected
            print('  %s vs after: used %+d B, quota %+d B, available %+d B' %
                  (stage, rec[0] - ref[0], rec[3] - ref[3],
                   (rec[3] - rec[0]) - (ref[3] - ref[0])))
    else:
        assert len(sizes) == 1
    return value(steps['after'])[0]


if __name__ == '__main__':
    history()
    sizes = elf()
    print('RW extents in bytes', sizes)
    raster = pages(952 * 1023 * 4)
    static = sum(sizes.values()) + raster
    print('ELF %d, private canvas %d, combined %d, budget left %d B' %
          (sum(sizes.values()), raster, static, target - static))
    trials = json.loads((out / 'trials.json').read_text())
    order = 'D1 C1 B1 A1 A2 B2 C2 D2 A3 D3'.split()
    assert [t['id'] for t in trials] == order
    assert len({t['package_sha256'] for t in trials if t['id'][0] != 'B'}) == 1
    assert len({t['package_sha256'] for t in trials}) == 2
    assert len({t['html_override'] for t in trials}) == 3
    for k in 'ABCD':
        assert len({(t['package_sha256'], t['html_override']) for t in trials if t['id'][0] == k}) == 1
    used = {item['id']: check(item) for item in trials}
    avg = {k: mean(used[k + n] for n in '12') for k in 'ABCD'}
    for k, n in avg.items():
        print(k, 'post mean %.4f MiB, above target %.4f, net of raster and ELF %.4f' %
              (n / MiB, (n - target) / MiB, (n - static) / MiB))
    for x, y in ['AB', 'BC', 'CD', 'AC', 'AD']:
        print(f'{x}-{y}', 'mean %.4f MiB' % ((avg[x] - avg[y]) / MiB),
              'pairs', [(used[x + n] - used[y + n]) / MiB for n in '12'])
