#!/usr/bin/env python3
"""Read only tracked GENODE-061 measurements. All arithmetic is in bytes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

out = Path(__file__).resolve().parents[1] / 'sources'
sys.path.insert(0, str(next(out.parents[2].glob('17/GENODE-010--*/scripts/10-serial'))))
from fleet_db import children

M = 1 << 20


def series(name):
    return json.loads((out / 'startup' / (name + '.json')).read_text())


def ui(item):
    v, w = list(children(item['report']))
    assert v[:2] == ['tasks_ui', 'blink_window'] and w[0] == 'tasks'
    return v[4], v[5]


def fields(line):
    return {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', line)}


def page(n):
    return (n + 4095) // 4096 * 4096


def baseline():
    cases = {'H' + x['case']: x for x in json.loads((out / 'static.json').read_text())['measurements']}
    entry = series('entry')['runs']
    vera = series('vera')['runs']
    print('render                 stock B      probe B       vera B     saved B      RGB SHA256')
    for k in ('Hempty', 'Hplain', 'Hgrid'):
        a = cases[k]
        b, c = [r[k]['checkpoints']['static'] for r in (entry, vera)]
        assert a['sha256'] == entry[k]['inputs']['html_override'] == vera[k]['inputs']['html_override']
        assert a['interior'] == b['interior'] == c['interior']
        assert ui(a) == ui(b)
        print(f"{k:16} {ui(a)[0]:12} {ui(b)[0]:12} {ui(c)[0]:12} {ui(a)[0]-ui(c)[0]:11}     {b['interior'][:12]}")
    print('case                  loaded B       libc B      ctors B      added B     pthread requests B')
    for k, r in {**entry, **series('entryapp')['runs']}.items():
        values = [fields(s)['used'] for s in r['trace'] if s.startswith('PD61 ')]
        assert len(values) == 3
        sizes = [fields(s)['requested'] for s in r['trace'] if s.startswith('THREAD61 ')]
        print(f"{k:16}", ' '.join(f'{n:12}' for n in values), f'{values[2]-values[0]:12}', sizes)


def stages(run):
    cuts = []
    raster = 0
    cur = None
    for line in run['trace']:
        if line.startswith('RASTER61 '):
            raster = page(fields(line)['bytes'])
        if line.startswith('PD61 '):
            name = line.split('stage=')[1].split()[0]
            cur = dict(stage=name, raster=raster, **fields(line))
            cuts.append(cur)
        if cur is None:
            continue
        if line.startswith('LIB61 '):
            assert line.split()[1] == 'stage=' + cur['stage']
            cur.update(fields(line))
        if line.startswith('CODE_BACKED '):
            cur.setdefault('code', int(line.split()[1]))
        if line.startswith('DATA59 '):
            cur.setdefault('data', fields(line)['backed'])
        if line.startswith('PA backing_kib='):
            cur.setdefault('pa', fields(line)['backing_kib'] * 1024)
        if line.startswith('ANON '):
            cur.setdefault('direct', fields(line)['bytes'])
        if line.startswith('JSHEAP '):
            cur.setdefault('js', fields(line))
    return cuts


def show_profile(k, run):
    cuts = stages(run)
    assert cuts[0]['stage'] == 'loaded'
    assert all('heap' in c for c in cuts)
    assert all(0 <= c['objects'] <= c['chunks'] <= c['heap'] for c in cuts)
    print(k, 'KiB, nested malloc chunks and JS live are excluded from the sum')
    print('phase             used   delta    heap     anon  stacks     PA   code   data raster    rest   chunks   js-live')
    prev = 0
    seen = set()
    for c in cuts:
        used = c['used']
        values = [c.get(x, 0) for x in ('heap','anon','stacks','pa','code','data','raster')]
        other = used - sum(values)
        name = c['stage']
        if name not in seen:
            line = [used, used-prev, *values, other, c['chunks']]
            js = c.get('js', {}).get('used')
            print(f'{name:16}' + ''.join(f'{x/1024:7.0f}' for x in line),
                  '-' if js is None else f'{js/1024:9.1f}')
        seen.add(name)
        prev = used
    idle = [c for c in cuts if c['stage'] == 'idle']
    for label, point in run['checkpoints'].items():
        if not point.get('idle'):
            continue
        c = idle[point['idle'] - 1]
        parent = ui(point)[0]
        print(f"  {label} parent={parent} diff_from_sample={parent-c['used']} idle={point['idle']}",
              'child', json.dumps(c, sort_keys=True))
    requests = Counter((fields(s)['tag'], fields(s)['len']) for s in run['trace'] if s.startswith('REQUEST59 '))
    for (tag, size), n in sorted(requests.items()):
        print(f'  calls tag={tag} size={size} count={n}')


def compare(names):
    first = {}
    print('series,application,phase,ui_bytes,caps,compared_with,saved_bytes,interior_sha256,equal_pixels')
    for name in names:
        for case, data in series(name)['runs'].items():
            for label, point in data['checkpoints'].items():
                key = (case.rstrip('0123456789') if not case.startswith('H') else case, label)
                before, base = first.setdefault(key, (name, point))
                used, caps = ui(point)
                print(','.join(map(str, [name, case, label, used, caps, before, ui(base)[0]-used,
                      point['interior'], int(point['interior'] == base['interior'])])))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--profile', action='store_true')
    cli.add_argument('series', nargs='*')
    args = cli.parse_args()
    if not args.series:
        baseline()
    elif args.profile:
        for name in args.series:
            for key, data in series(name)['runs'].items():
                show_profile(name + '/' + key, data)
    else:
        compare(args.series)
