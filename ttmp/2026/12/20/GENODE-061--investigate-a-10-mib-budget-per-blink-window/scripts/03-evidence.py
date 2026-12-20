#!/usr/bin/env python3
"""Keep reports, input identities, selected UI trace records and original QEMU screenshots."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
from PIL import Image, ImageChops

out = Path(__file__).resolve().parents[1] / 'sources'
local = out / 'local'
frames = out / 'screenshots'
frames.mkdir(exist_ok=True)


def capture(tag):
    trial = local / tag
    item = json.loads((trial / 'inputs.json').read_text())
    assert item['id'] == tag
    lines = (trial / 'boot.serial').read_text(errors='replace').splitlines()
    ui = [line.split('tasks_ui] ', 1)[1] for line in lines if 'tasks_ui] ' in line]
    assert not any('request refused' in s for s in ui)
    item['trace'] = [s for s in ui if s.startswith((
        'blink starting ', 'blink resized ', 'PRESENT ', 'CODE_BACKED ', 'PA backing_kib=',
        'PAGER56 ', 'RET59 ', 'blink Studio view ', 'blink PROBE61 ', 'blink first frame '))]
    item['warnings'] = {kind: sum(kind in s for s in ui)
                        for kind in ['munmap:', 'minherit:', 're-acquire file descriptor']}
    item['samples'] = {}
    images = []
    for stage in (['before', 'after', 'zoom', 'restore'] if tag.endswith('3') else ['before', 'after']):
        png = trial / ('probe61' + tag + stage + '.png')
        images.append(Image.open(png).convert('RGB'))
        item['samples'][stage] = {
            'report': (trial / (stage + '.report')).read_text(),
            'screen_sha256': hashlib.sha256(png.read_bytes()).hexdigest()
        }
        if tag.endswith('1') or tag == 'A3':
            shutil.copyfile(png, frames / (tag + '-' + stage + '.png'))
    # A0/C8 put the client in the right tile. Exclude the title and pointer at the divider.
    rect = (970, 56, 1910, 1070)
    assert all(i.size == (1920, 1080) for i in images)
    changed = ImageChops.difference(*(i.crop(rect) for i in images[:2])).getbbox()
    assert changed, f'{tag} has no visible update'
    item['difference'] = {'region': rect, 'changed_bounds_in_region': changed}
    print(tag, changed)
    return item


if __name__ == '__main__':
    if not sys.argv[1:]:
        raise SystemExit('supply completed trial IDs in boot order')
    rows = [capture(tag) for tag in sys.argv[1:]]
    (out / 'trials.json').write_text(json.dumps(rows, indent=2) + '\n')
