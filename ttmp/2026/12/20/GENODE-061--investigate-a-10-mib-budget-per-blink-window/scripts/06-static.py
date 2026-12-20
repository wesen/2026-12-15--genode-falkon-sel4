#!/usr/bin/env python3
"""Refresh only the static-document evidence from retained local boot outputs."""
from pathlib import Path
from hashlib import sha256
import json
import shutil
import sys
from PIL import Image
from documents import document, CASES

ticket = Path(__file__).resolve().parents[1]
out = ticket / 'sources'
local = out / 'local'
sys.path.insert(0, str(next(ticket.parents[1].glob('17/GENODE-010--*/scripts/10-serial'))))
from fleet_db import children


def collect():
    failed = (local / 'Sempty/boot.serial').read_text(errors='replace')
    errors = [s for s in failed.splitlines() if 'Blink document did not create' in s
              or 'local document: renderer startup' in s]
    # Fleet retried startup in the no-script pilot. Preserve every attempt.
    assert errors and len(errors) % 2 == 0
    assert all('script context' in s for s in errors[::2])
    assert all('renderer startup' in s for s in errors[1::2])
    results = []
    for case, (elements, extra) in CASES.items():
        name = 'H' + case
        run = local / name
        log = (run / 'boot.serial').read_text(errors='replace')
        lines = [s.split('tasks_ui] ')[-1] for s in log.splitlines() if 'tasks_ui] ' in s]
        assert 'blink resized 952x1023' in lines and 'blink Blink inline HTML parsed' in lines
        assert not any('renderer startup' in s for s in lines)
        report = (run / 'static.report').read_text()
        view, worker = list(children(report))
        assert view[:2] == ['tasks_ui', 'blink_window'] and worker[0] == 'tasks'
        png = run / ('probe61' + name + 'static.png')
        with Image.open(png) as img:
            # Exclude the dividers and center pointer, include most of the 896 px grid.
            inside = img.convert('RGB').crop((970, 56, 1910, 1070))
            pixels = sha256(inside.tobytes()).hexdigest()
        data = document(case).encode()
        digest = sha256(data).hexdigest()
        assert json.loads((run / 'inputs.json').read_text())['html_override'] == digest
        print(case, len(data), 'bytes', view[4] / 2**20, 'MiB', view[5], 'caps', pixels[:12])
        if case in ('empty', 'plain', 'row', 'grid'):
            shutil.copyfile(png, out / 'screenshots' / (name + '.png'))
        results.append(dict(case=case, cells=elements, extra_rules=extra, html_bytes=len(data),
                            sha256=digest, interior=pixels, report=report,
                            trace=[s for s in lines if s.startswith(('PRESENT ', 'PA ', 'CODE_BACKED ',
                                                                   'blink resized ', 'blink starting '))]))
    assert len({s['interior'] for s in results[-3:]}) == 1
    failed_input = json.loads((local / 'Sempty/inputs.json').read_text())['html_override']
    assert failed_input == sha256(document('noscript').encode()).hexdigest()
    evidence = dict(failed_html=document('noscript'),
                    failed_trace=errors, measurements=results)
    (out / 'static.json').write_text(json.dumps(evidence, indent=2) + '\n')


if __name__ == '__main__':
    collect()
