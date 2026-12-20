#!/usr/bin/env python3
"""Run from the Genode tree. One fresh Tasks PD per argument, e.g. A1 B1 C1 D1 D2 C2 B2 A2."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import time

here = Path(__file__).resolve().parent
month = here.parents[2]
old = next(month.glob('19/GENODE-060--*'))
ten = next(month.glob('17/GENODE-010--*')) / 'scripts'
monitor = next(month.glob('17/GENODE-006--*')) / 'scripts/04-monitor.py'
studio = Path('repos/gems/experiments/workspace/studio').resolve()
sys.path[:0] = [str(studio), str(ten / '10-serial')]
from deploy import build_package, exchange
from fleet_db import children

base = old / 'sources/local/mem62.img'
local = here.parent / 'sources/local'
mini = """return function Mini({state}){return React.createElement("h1", null,
  state.tasks.length ? state.tasks[0].title : "Ready")}"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def variant(mode, work):
    if mode in 'AB':
        return base, None
    script = sp.check_output([studio.parent / 'node_modules/.bin/esbuild', here / '01-document.ts',
                              '--define:TEXT_MODE=' + str(mode == 'C').lower(), '--minify'])
    html = work / 'index.html'
    html.write_bytes(b'<!doctype html><meta charset=utf-8><body><script>' + script + b'</script>')
    # GENODE-060 derives its output path from the script's location. Relocate that
    # helper to keep the original image and other experiments untouched.
    dest = work / 'sources/local'
    dest.mkdir(parents=True)
    tool = work / 'scripts/02-image.sh'
    tool.parent.mkdir()
    original = (old / 'scripts' / tool.name).read_text()
    # All target directories already exist. Do not run debugfs mkdir on them.
    start = original.index('    # debugfs reports')
    stop = original.index('    debugfs -w -R "rm ', start)
    tool.write_text((original[:start] + original[stop:]).replace(
        'e2fsck -fn "$work/volume" >/dev/null 2>&1', 'e2fsck -fn "$work/volume"'))
    sp.run(['bash', tool, base, 'subset', 'raw/fleet/local/index.html=' + str(html)], check=True)
    return dest / 'subset.img', digest(html.read_bytes())


def trial(tag, pkg, zoom):
    mode = tag[0]
    target = local / tag
    target.mkdir()
    serial = target / 'boot.serial'
    tagname = 'probe61' + tag
    sock = '../' + tagname + '.operator'
    package = dict(pkg, view=mini) if mode == 'B' else pkg
    if Path(sock).exists() or Path('../' + tagname + '.sock').exists():
        raise RuntimeError('guest name already in use')

    def op(**command):
        reply = exchange(sock, command)[0]
        if 'error' in reply:
            raise RuntimeError(reply['error'])
        return reply

    def screen(action):
        sp.run([sys.executable, '-B', monitor, '--frames', target, tagname, action], check=True)

    def log():
        return serial.read_text(errors='replace')

    def wait(label, predicate):
        deadline = time.monotonic() + 100  # GENODE-060 boot watchdog, not a measurement
        while guest.poll() is None and time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.3)  # same readiness polling as 07-fill.mjs
        raise RuntimeError(f'{tag}: {label}, exit={guest.poll()}')

    def evidence(stage):
        time.sleep(12)  # match GENODE-060 14-memory.sh
        inspection = op(op='inspect', id='tasks')
        assert inspection['state'] == 'ready'
        report = inspection['report']
        (target / (stage + '.report')).write_text(report)
        print(tag, stage, list(children(report)))
        screen('shot:' + tagname + stage)

    with tempfile.TemporaryDirectory(dir=target) as tmp:
        work = Path(tmp)
        image, html = variant(mode, work)
        (target / 'inputs.json').write_text(json.dumps({
            'id': tag, 'html_override': html, 'view_sha256': digest(package['view'].encode()),
            'package_sha256': digest(json.dumps(package, sort_keys=True).encode())
        }, indent=2) + '\n')
        with serial.open('wb') as output:
            guest = sp.Popen(['flock', '-n', '/tmp/genode-fleet.lock', 'bash', ten / '03-boot.sh',
                              image, tagname, work / 'run.qcow2', '2', '12288', 'memfd',
                              '', 'none', '', 'fleet'], stdout=output, stderr=sp.STDOUT)
        try:
            wait('boot', lambda: 'Fleet ready packages=' in log() and 'DESK frame=1 ' in log())
            op(op='install', package=package)
            op(op='start', id='tasks')
            wait('worker', lambda: op(op='inspect', id='tasks')['state'] == 'ready')
            token = 'PROBE61 generation=' if html else r'Studio view tasks instance=\d+ version=\d+ generation='
            wait('initial state', lambda: re.search(token + r'0\b', log()))
            screen('sendkey f12')
            evidence('before')
            reply = op(op='call', id='tasks', method='add', args='First light')
            print(tag, reply)
            assert reply['value'] == 1
            wait('updated state', lambda: re.search(token + r'[1-9]\d*\b', log()))
            evidence('after')
            if zoom:
                # The first Super+F expands the focused window. The second restores it.
                for stage in ('zoom', 'restore'):
                    screen('sendkey meta_l-f')
                    evidence(stage)
            if 'notebook request refused' in log():
                raise RuntimeError('overlapping calls to Channel::Client')
        finally:
            if guest.poll() is None:
                screen('quit')
            guest.wait()
        if guest.returncode:
            raise RuntimeError('QEMU exited unsuccessfully')


if __name__ == '__main__':
    local.mkdir(parents=True, exist_ok=True)
    pkg = build_package(studio / 'apps/tasks', quiet=True)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--zoom', action='store_true')
    cli.add_argument('cases', nargs='+')
    args = cli.parse_args()
    for tag in args.cases:
        if not re.fullmatch('[ABCD][0-9]+', tag):
            raise SystemExit('expected a case letter followed by a run number')
        trial(tag, pkg, args.zoom)
