#!/usr/bin/env python3
"""Read the guest reports and compare all 1,920 x 1,080 RGB samples, including chrome."""
import hashlib
import json
from pathlib import Path
import shutil
import sys

from PIL import Image, ImageChops

root = Path(__file__).resolve().parents[1]
out = root / 'sources'
previous = next(root.parent.glob('GENODE-061--*')) / 'sources/startup/screenshots'
serial = next(root.parents[1].glob('17/GENODE-010--*')) / 'scripts/10-serial'
sys.path.insert(0, str(serial))
from fleet_db import children


def pixels(path):
    with Image.open(path) as f:
        return f.convert('RGB')


def compare(image, other):
    ref = pixels(other)
    assert image.size == ref.size
    diff = ImageChops.difference(image, ref)
    # The maximum channel difference is zero only for identical RGB triples.
    r, g, b = diff.split()
    return image.width * image.height - ImageChops.lighter(r, ImageChops.lighter(g, b)).histogram()[0]


for name in sys.argv[1:]:
    run = out / 'local' / name / 'A1'
    snapshots = out / 'screenshots'
    snapshots.mkdir(exist_ok=True)
    data = json.loads((run / 'inputs.json').read_text())
    assert data['html_override'] is None
    data['checkpoints'] = {}
    for stage in ('before','after','zoom','restore','rows10','rows100','toggle1','toggle2','toggle100'):
        report = run / (stage + '.report')
        if not report.exists():
            continue
        text = report.read_text()
        used = {child[0]: child[4:] for child in children(text)}
        source = run / ('probe61A1' + stage + '.png')
        pic = pixels(source)
        item = dict(report=text, ram_bytes_and_caps=used, size=pic.size,
                    rgb_sha256=hashlib.sha256(pic.tobytes()).hexdigest())
        old = previous / ('normal-' + stage.removeprefix('rows') + '.png')
        if old.exists():
            item['archived_pixel_differences'] = compare(pic, old)
        ref = out / 'local/reference/A1' / source.name
        if ref.exists() and name != 'reference':
            item['reference_pixel_differences'] = compare(pic, ref)
        if stage == 'toggle100':
            item['differences_from_rows100'] = compare(pic, run / 'probe61A1rows100.png')
        data['checkpoints'][stage] = item
        if name == 'growth' and old.exists():
            shutil.copyfile(source, snapshots / (stage + '.png'))
        print(name, stage, round(used['tasks_ui'][0] / 2**20, 3), used['tasks_ui'][1],
              {k:v for k,v in item.items() if 'differences' in k})
    assert len(data['checkpoints']) == (9 if name == 'growth' else 4)
    (out / (name + '.json')).write_text(json.dumps(data, indent=2) + '\n')
