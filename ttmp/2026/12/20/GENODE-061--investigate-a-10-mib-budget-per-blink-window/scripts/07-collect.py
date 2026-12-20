#!/usr/bin/env python3
"""Archive local checkpoints and original QEMU evidence for the four growth curves."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
from PIL import Image

out = Path(__file__).resolve().parents[1] / 'sources'
local = out / 'local'


def capture(kind):
    tag = 'V' + kind + '1'
    root = local / tag
    original = json.loads((root / 'inputs.json').read_text())
    lines = (root / 'boot.serial').read_text(errors='replace').splitlines()
    original['events'] = [line.split('] ', 1)[1] for line in lines if '] ' in line and
                          any(word in line for word in ('DESK frame=', 'M61 scene ',
                              'DESK mounted ', 'blink resized 624x524', 'blink Studio view '))]
    assert not any('DESK refused scene' in s for s in lines)
    stages = []
    for path in sorted(root.glob('[0-9].json')):
        sample = json.loads(path.read_text())
        step = sample['step']
        png = root / ('probe61' + tag + str(step) + '.png')
        sample['png'] = hashlib.sha256(png.read_bytes()).hexdigest()
        with Image.open(png) as image:
            assert image.size == (1920, 1080)
            rgb = image.convert('RGB')
            sample['screen'] = hashlib.sha256(rgb.tobytes()).hexdigest()
            sample['tiles'] = []
            for i in range(sample['count']):
                x, y = i % 3 * 640 + 8, i // 3 * 540 + 8
                tile = rgb.crop((x, y, x + 624, y + 524))
                assert tile.getextrema()[0][0] < tile.getextrema()[0][1], 'uniform tile'
                sample['tiles'].append(hashlib.sha256(tile.tobytes()).hexdigest())
        if step == 4 or 'titles' in sample or (kind == 'shared' and step in (0, 1, 6)):
            shutil.copyfile(png, out / 'screenshots' / f'{kind}-{step}.png')
        print(kind, step, sample['count'], sample['layers'], len(sample['samples']),
              sample['samples'][-1][1:3], sample['screen'][:12], len(set(sample['tiles'])))
        if 'titles' in sample:
            assert kind == 'studio' and step == 5 and len(stages) == 5
            assert all(a != b for a,b in zip(sample['tiles'],stages[-1]['tiles']))
            assert len(set(sample['tiles'])) == len(sample['titles']) == 6
            original['edited'] = sample
        else:
            stages.append(sample)
    original['stages'] = stages
    return original


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--series', help='compare external windows against the retained views')
    args = cli.parse_args()
    modes = ['shared', 'flat', 'split', 'studio']
    if args.series:
        local = local / args.series
        options = json.loads((local / 'series.json').read_text())['options']
        assert options['views'] and options['cases'] in (['split1', 'studio1'], ['studio1'])
        modes = [name[:-1] for name in options['cases']]
        if options['rom_script']:
            log = (local / 'Vstudio1/boot.serial').read_text(errors='replace')
            for app in ['tasks', 'task1', 'task2', 'task3', 'task4', 'task5']:
                assert log.count(app + '_ui] blink Studio ran the external source in the main world') == 1, app
        out = out / 'startup' / args.series
        (out / 'screenshots').mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local / 'series.json', out / 'series.json')
    data = {mode: capture(mode) for mode in modes}
    if args.series and options.get('edit_six'):
        assert 'edited' in data['studio']
    (out / 'views.json').write_text(json.dumps(data, indent=2) + '\n')
