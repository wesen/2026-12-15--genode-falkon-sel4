#!/usr/bin/env python3
"""Keep only per-PD evidence for successful series. Run from the prepared tree."""
import argparse
import json
from pathlib import Path
from hashlib import sha256
import re
import sys
from PIL import Image

here = Path(__file__).resolve().parent
sources = here.parent / 'sources'
local = sources / 'local'
sys.path.insert(0, str(next(here.parents[2].glob('17/GENODE-010--*/scripts/10-serial'))))
from fleet_db import children


def take(root):
    name = root.name
    serial = (root / 'boot.serial').read_bytes()

    def messages(data):
        return [s.split('tasks_ui] ', 1)[1] for s in data.decode(errors='replace').splitlines()
                if 'tasks_ui] ' in s]

    lines = messages(serial)
    assert lines.count('blink starting studio 800x768') == 1
    assert 'blink resized 952x1023' in lines
    assert 'blink first frame studio' in lines
    assert not any('local document:' in s or 'notebook request refused' in s for s in lines)
    checkpoints = {}
    for report in sorted(root.glob('*.report')):
        text = report.read_text()
        view, worker = list(children(text))
        assert (view[0], worker[0]) == ('tasks_ui', 'tasks')
        # Same tile interior as script 06, excluding the frame and pointer.
        with Image.open(root / ('probe61' + name + report.stem + '.png')) as img:
            assert img.size == (1920, 1080)
            rgb = img.convert('RGB')
            pixels = rgb.crop((970, 56, 1910, 1070)).tobytes()
            frame = sha256(rgb.tobytes()).hexdigest()
        checkpoints[report.stem] = dict(report=text, interior=sha256(pixels).hexdigest(), screen=frame)
        offset = report.with_suffix('.offset')
        if offset.exists():
            prefix = messages(serial[:int(offset.read_text())])
            checkpoints[report.stem]['idle'] = sum(s.startswith('PD61 stage=idle ') for s in prefix)
            begin = report.with_suffix('.begin')
            if begin.exists():
                start = messages(serial[:int(begin.read_text())])
                checkpoints[report.stem]['idle_at_request'] = sum(s.startswith('PD61 stage=idle ') for s in start)
    if name.startswith('H'):
        assert set(checkpoints) == {'static'}
    else:
        assert {'before', 'after'} <= set(checkpoints)
        assert checkpoints['before']['interior'] != checkpoints['after']['interior']
        assert any(re.search(r'generation=[1-9]', s) for s in lines)
    if 'zoom' in checkpoints:
        assert [s for s in lines if s.startswith('blink resized ')] == [
            'blink resized 952x1023', 'blink resized 1918x1031', 'blink resized 952x1023']
        assert checkpoints['after']['interior'] == checkpoints['restore']['interior']
    filled = {}
    cycle = {}
    if 'rows100' in checkpoints:
        assert 'rows10' in checkpoints and 'restore' in checkpoints
        for key in ('rows10', 'rows100'):
            filled[key] = checkpoints.pop(key)
        assert len({c['interior'] for c in [checkpoints['restore'], *filled.values()]}) == 3
    if 'toggle100' in checkpoints:
        start = filled.get('rows100', checkpoints['restore'])
        for key in ('toggle1','toggle2','toggle100'):
            cycle[key] = checkpoints.pop(key)
        assert cycle['toggle1']['interior'] != start['interior']
        # The meter can still display the previous value immediately after
        # reversing a toggle. Compare the same transition after 2 and 100.
        assert cycle['toggle2']['screen'] == cycle['toggle100']['screen']
        if 'reclaimed' in checkpoints:
            cycle['reclaimed'] = checkpoints.pop('reclaimed')
            assert sum(s.startswith('PRESS59 ') for s in lines) == 1
    if cycle or filled:
        # Duplicate reads of the same generation can occur. Every transition
        # must be in order in this run of exactly one Studio package.
        ordered = []
        for text in lines:
            m = re.fullmatch(r'blink Studio view tasks instance=1 version=2 generation=(\d+)', text)
            if m and (not ordered or int(m[1]) != ordered[-1]):
                ordered.append(int(m[1]))
        n = 100 if filled else 1
        assert ordered == list(range(n + 1 + (100 if cycle else 0))), ordered
        if filled:
            filled['generations'] = ordered[:n+1]
        if cycle:
            cycle['generations'] = ordered[n:]
    warnings = dict(munmap=sum('munmap: failed to lookup' in s for s in lines),
                    weak_symbols=sorted(re.findall("symbol not found: '([^']+)'", '\n'.join(lines))),
                    rejected=sum('notebook request refused' in s for s in lines))
    selected = ('FILE61 ', 'FPOOL61 ', 'INTERNAL61 ', 'PRESS59 ', 'MAP61 ', 'STORE61 ', 'RASTER61 ', 'PD61 ', 'LIB61 ', 'THREAD61 ', 'M61 ', 'JSHEAP ', 'ANON ', 'DATA59 ', 'PA ',
                'CODE_BACKED ', 'RET59 ', 'PAGER56 ', 'CAPACITY ', 'REQUEST59 ', 'PRESENT ', 'blink resized', 'blink first frame',
                'blink Blink ', 'blink starting', 'PA61 ', 'SITE61 ', 'ROW61 ', 'VM61 ')
    return dict(inputs=json.loads((root / 'inputs.json').read_text()), checkpoints=checkpoints,
                **({'fill': filled} if filled else {}), **({'cycle': cycle} if cycle else {}),
                warnings=warnings,
                trace=[s for s in lines if s.startswith(selected)])


def collect(series):
    folder = local / series
    info = json.loads((folder / 'series.json').read_text())
    targets = [p for p in sorted(folder.iterdir()) if p.is_dir()]
    assert len(targets) == len(info['options']['cases'])
    if info['options'].get('rom_script'):
        for target in targets:
            log = (target / 'boot.serial').read_text(errors='replace')
            copied = info['options'].get('recipe', {}).get('copy_script')
            route = 'copied' if copied else 'external'
            assert log.count(f'tasks_ui] blink Studio ran the {route} source in the main world') == 1
    if info['options'].get('script_free'):
        for target in targets:
            log = (target / 'boot.serial').read_text(errors='replace')
            assert log.count('tasks_ui] blink Static document has no main world binding') == 1
            assert 'tasks_ui] blink Blink main world bound' not in log
    if info['options'].get('packs'):
        for run in targets:
            log = (run / 'boot.serial').read_text(errors='replace')
            assert log.count('DESK JS Blink native packs en-US ready') == 1
            assert log.count('tasks_ui] blink Blink native packs en-US ready') == 1
    result = dict(**info, runs={path.name: take(path) for path in targets})
    dst = sources / 'startup'
    dst.mkdir(exist_ok=True)
    (dst / (series + '.json')).write_text(json.dumps(result, indent=2) + '\n')


def run(series):
    return json.loads((sources / 'startup' / (series + '.json')).read_text())['runs']


def summarise(series):
    for name, data in run(series).items():
        print(series, name)
        for line in data['trace']:
            if line.startswith('PD61 stage='):
                print(' ', line)
        for phase, item in data['checkpoints'].items():
            view, worker = list(children(item['report']))
            print(' ', phase, 'ui', view[4], 'caps', view[5], 'worker', worker[4], item['interior'][:12])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--collect', action='store_true')
    cli.add_argument('series', nargs='+')
    args = cli.parse_args()
    for series in args.series:
        if args.collect:
            collect(series)
        summarise(series)
