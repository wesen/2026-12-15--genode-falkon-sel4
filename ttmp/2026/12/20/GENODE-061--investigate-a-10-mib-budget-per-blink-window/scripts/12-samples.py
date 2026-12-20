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
            pixels = img.convert('RGB').crop((970, 56, 1910, 1070)).tobytes()
        checkpoints[report.stem] = dict(report=text, interior=sha256(pixels).hexdigest())
        offset = report.with_suffix('.offset')
        if offset.exists():
            prefix = messages(serial[:int(offset.read_text())])
            checkpoints[report.stem]['idle'] = sum(s.startswith('PD61 stage=idle ') for s in prefix)
    if name.startswith('H'):
        assert set(checkpoints) == {'static'}
    else:
        assert {'before', 'after'} <= set(checkpoints)
        assert checkpoints['before']['interior'] != checkpoints['after']['interior']
        assert any(re.search(r'generation=[1-9]', s) for s in lines)
    selected = ('RASTER61 ', 'PD61 ', 'LIB61 ', 'THREAD61 ', 'M61 ', 'JSHEAP ', 'ANON ', 'DATA59 ', 'PA ',
                'CODE_BACKED ', 'RET59 ', 'PAGER56 ', 'CAPACITY ', 'REQUEST59 ', 'PRESENT ', 'blink resized', 'blink first frame',
                'blink Blink ', 'blink starting', 'PA61 ', 'SITE61 ', 'ROW61 ', 'VM61 ')
    return dict(inputs=json.loads((root / 'inputs.json').read_text()), checkpoints=checkpoints,
                trace=[s for s in lines if s.startswith(selected)])


def collect(series):
    folder = local / series
    info = json.loads((folder / 'series.json').read_text())
    targets = [p for p in sorted(folder.iterdir()) if p.is_dir()]
    assert len(targets) == len(info['options']['cases'])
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
