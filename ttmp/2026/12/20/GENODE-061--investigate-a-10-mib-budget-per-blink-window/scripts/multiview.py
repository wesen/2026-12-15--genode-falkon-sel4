"""Benchmark one Atlas document with Genode views, regular DOM content, or Fleet windows."""
import json
from pathlib import Path
import re
import subprocess as sp
import time
from documents import BASE, CONTENT

MODES = ['shared', 'flat', 'split', 'studio']


def pages(mode, here, studio, work):
    code = sp.check_output([studio.parent / 'node_modules/.bin/esbuild', here / '05-atlas.ts',
                            '--define:MODE=' + json.dumps(mode),
                            '--define:CONTENT=' + json.dumps(CONTENT), '--minify'])
    shell = work / 'desktop.html'
    shell.write_bytes(BASE.encode() + b'<script>' + code + b'</script>')
    files = {'desktop_shell': shell}
    if mode == 'split':
        card = work / 'card.html'
        card.write_text(BASE + '<article>' + CONTENT + '</article><script>0</script>')
        files['fleet'] = card
    return files


TITLES = ('Review the startup trace', 'Check the font cache', 'Measure the first frame',
          'Inspect the worker heap', 'Compare the six tiles', 'Save the guest report')


def run(mode, target, name, pkg, screen, op, log, wait, edit_six=False):
    external = mode in ('split', 'studio')
    sequence = [0, 1, 2, 4, 6] if external else [0, 1, 2, 4, 6, 1, 0]
    if edit_six:
        assert mode == 'studio'
        sequence.append(len(TITLES))
    previous = 0
    screen('sendkey f12')
    for step, count in enumerate(sequence):
        layers = 0 if mode == 'flat' else count
        if external:
            for i in range(previous, count):
                app = 'tasks' if not i else 'task' + str(i)
                op(op='install', package=dict(pkg, id=app))
                op(op='start', id=app)
                wait('worker ' + app, lambda: op(op='inspect', id=app)['state'] == 'ready')
                wait('geometry ' + app, lambda: app + '_ui] blink resized 624x524' in log())
                if mode == 'studio':
                    wait('Studio ready', lambda: 'Studio view ' + app + ' instance=' in log())
        elif step:
            screen('sendkey meta_l')
        edited = edit_six and step == len(sequence)-1
        if edited:
            for i, title in enumerate(TITLES):
                child = 'task' + str(i) if i else 'tasks'
                reply = op(op='call', id=child, method='add', args=title)
                assert reply['value'] == 1
                expect = re.compile(r'blink Studio view ' + child +
                                    r' instance=\d+ version=\d+ generation=1\b')
                wait('first update for ' + child, lambda: expect.search(log()))
        mark = f'M61 scene step={0 if external else step} n={count} layers={layers}'
        wait(mark, lambda: mark in log())
        time.sleep(12)
        lines = log().splitlines()
        start = max(i for i, s in enumerate(lines) if mark in s)
        segment = lines[start:]
        assert any('DESK frame=' in s and f'layers={layers}' in s for s in segment)
        records = [json.loads(s.split('M61 ram ')[1]) for s in segment if 'M61 ram [' in s]
        print(name, step, count, 'shell records', len(records), records[-1:] or 'missing')
        info = dict(step=step, count=count, layers=layers, samples=records)
        if external and count:
            info['report'] = op(op='inspect', id='tasks')['report']
        if edited:
            info['titles'] = list(TITLES)
        (target / f'{step}.json').write_text(json.dumps(info, indent=2) + '\n')
        screen('shot:' + name + str(step))
        previous = count
