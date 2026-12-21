#!/usr/bin/env python3
"""Validate the captured Fleet experiment, and save comparable startup diagnostics."""
from pathlib import Path
from PIL import Image
import hashlib
import json
import re

out = Path(__file__).resolve().parents[1] / 'sources'
local = out/'local'


def data(name):
    return json.loads((out/(name+'.json')).read_text())


def boot(path):
    serial = (path/'boot.serial').read_text(errors='replace')
    queries = re.findall(r'child "depot_rom" requests resources: ram_quota=(\d+)([KM]?)', serial)
    return dict(
        ram_requests=len(queries),
        requested_bytes=sum(int(n) * dict(K=1024, M=1024**2).get(unit, 1) for n,unit in queries),
        rom_pd_warnings=serial.count('available in PD session of init -> runtime -> depot_rom'),
        failed_fs_upgrades=serial.count('depot_rom: RAM upgrade of File_system failed'),
        fcntl_errors=len(re.findall('unknown fd [0-9]+ passed to fcntl', serial)),
        missing_symbols=sorted(set(re.findall(r"symbol not found: '([^']+)'", serial))),
        munmap_warnings=serial.count('munmap: failed to lookup mmap region'),
        nested_signals=serial.count('attempt to handle the same signal context twice'),
    )


if not __debug__:
    raise SystemExit('run with assertions enabled')
runs = ('growth/A1', 'repeat/A1', 'mixed')
summaries = {}
for label, path in [('default-quota',local/'default-quota'),
                    ('option-only',local/'option-only'), ('release',local)]:
    summaries[label] = {k:boot(path/k) for k in runs}
    assert (path/'desktop.img.sha256').read_bytes() == (out/'image.sha256').read_bytes()
summaries['reference'] = {k:boot(local/k) for k in ('reference/A1','oldmix')}
(out/'startup.json').write_text(json.dumps(summaries,indent=2)+'\n')

for trial in ('growth','repeat'):
    row = data(trial)
    assert row['package_sha256'] == data('reference')['package_sha256']
    for step, item in row['checkpoints'].items():
        assert item['size'] == [1920,1080]
        if step in data('reference')['checkpoints']:
            assert item['reference_pixel_differences'] == 0, (trial,step)
        if step in ('after','zoom','rows10','rows100','toggle1','toggle100'):
            assert item['archived_pixel_differences'] == 0, (trial,step)
        assert item['ram_bytes_and_caps'].keys() == {'tasks','tasks_ui'}
    print(trial, len(row['checkpoints']), 'reports and RGB comparisons passed')

frames = data('growth')['checkpoints']
assert frames['toggle100']['differences_from_rows100'] == 0
assert frames['toggle1']['rgb_sha256'] != frames['rows100']['rgb_sha256']
assert frames['toggle2']['rgb_sha256'] == frames['rows100']['rgb_sha256']
assert 'version=2 generation=200' in (local/'growth/A1/boot.serial').read_text(errors='replace')
for p in sorted((out/'screenshots').glob('*.png')):
    source = data('mixed')['samples'] if p.stem in ('atlas','tiles') else frames
    with Image.open(p) as pic:
        digest = hashlib.sha256(pic.convert('RGB').tobytes()).hexdigest()
        assert digest == source[p.stem]['rgb_sha256'],p
for trial in ('oldmix','mixed'):
    samples = data(trial)['samples']
    for phase in ('tiles','atlas','restored'):
        for role, count in [('workers',7),('views',6)]:
            by_id = samples[phase][role]
            assert len(by_id)==count and by_id.keys()==samples['tiles'][role].keys()
            for unit in ('bytes','caps'):
                assert sum(v['used_'+unit] for v in by_id.values()) == samples[phase][role+'_'+unit]
print('Checked application identities, memory and capability totals, image hashes and complete toggle cycle')
for label, tests in summaries.items():
    print(label, [(k,v['ram_requests'],v['rom_pd_warnings'],v['failed_fs_upgrades']) for k,v in tests.items()])
