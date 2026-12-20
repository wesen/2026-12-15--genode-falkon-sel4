#!/usr/bin/env python3
"""Run from the Genode tree. One fresh Tasks PD per argument, e.g. A1 B1 C1 D1 D2 C2 B2 A2."""
import argparse
import hashlib
import os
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
from documents import CASES, document
import multiview

base = old / 'sources/local/mem62.img'
local = here.parent / 'sources/local'
mini = """return function Mini({state}){return React.createElement("h1", null,
  state.tasks.length ? state.tasks[0].title : "Ready")}"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def variant(mode, work, case=None):
    if case:
        data = document(case)
        if args.script_free:
            data = data.replace('<script>0</script>', '')
            assert '<script>' not in data
        return with_document(data.encode(), work)
    if mode in 'AB':
        return base, None
    script = sp.check_output([studio.parent / 'node_modules/.bin/esbuild', here / '01-document.ts',
                              '--define:TEXT_MODE=' + str(mode == 'C').lower(), '--minify'])
    return with_document(b'<!doctype html><meta charset=utf-8><body><script>' + script + b'</script>', work)


def with_document(content, work):
    html = work / 'index.html'
    html.write_bytes(content)
    return with_files({'fleet': html}, work)


def with_files(files, work):
    image, _ = replace_files({f'raw/{app}/local/index.html': path for app, path in files.items()}, work)
    hashes = {app: digest(path.read_bytes()) for app, path in files.items()}
    return image, hashes['fleet'] if len(hashes) == 1 and 'fleet' in hashes else hashes


def replace_files(files, work):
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
    replacements = [f'{name}={path}' for name, path in files.items()]
    sp.run(['bash', tool, base, 'subset', *replacements], check=True)
    return dest / 'subset.img', {name: digest(path.read_bytes()) for name, path in files.items()}


def deployed_text(config):
    part = sp.check_output(['sgdisk', '-i', '3', base], text=True)
    start = int(re.search(r'First sector: (\d+)', part)[1])
    return sp.check_output(['debugfs', '-R', 'cat /depot/lab/' + config,
                           f'{base}?offset={512 * start}'], text=True)


def native_packs(config, window, bad_size):
    # Source lengths come from the files installed in the same disk image.
    head, rest = config.split('\n', 1)
    assert head == 'config' or head.startswith('config | ')
    for key, name in [('resources', 'blink_resources.pak'), ('strings', 'blink_strings_en-US.pak')]:
        entry = '  + rom ' + name + '\n'
        assert rest.count(entry) == 1
        rest = rest.replace(entry, '')
        length = (window / name).stat().st_size
        if bad_size and key == 'resources':
            # First byte outside the page-rounded dataspace.
            length = (length + 4095) // 4096 * 4096 + 1
        head += f' | {key}_bytes: {length}'
    return head + '\n' + rest


def prepare_series(args, work):
    files = {}
    if args.window:
        window = local / args.window
        files['bin/x86_64/blink_window/local/blink_window'] = window / 'blink_window'
        if args.window != 'stock61':
            manifest = json.loads((window / 'variant.json').read_text())
            assert manifest['digest'] == digest((window / 'blink_window').read_bytes())
            if 'recipe' in manifest:
                args.recipe = manifest['recipe']
            args.packs = manifest['packs']
            args.rom_script = manifest.get('rom_script', False)
            # multiview.pages('studio', ...) modifies only desktop_shell.
            # The 'split' case replaces the Fleet HTML and cannot use the pinned ROM.
            pin_ok = (args.cases == ['studio1'] if args.views else
                      not args.static and all(k[0] in 'AB' for k in args.cases))
            if args.rom_script and not pin_ok:
                raise ValueError('external script test requires the pinned Studio document')
            if args.rows and not manifest['bands']:
                raise ValueError('raster_rows requires a band renderer')
        for name in ['blink_resources.pak', 'blink_strings_en-US.pak', 'icudtl.dat']:
            files['raw/blink_window/local/' + name] = window / name
    if args.probe_libc:
        files['raw/fleet/local/worker_libc.lib.so'] = local / 'probe_libc/worker_libc.lib.so'
    if args.allocator:
        if args.allocator in ('filemeter', 'fontrom', 'cleanfont'):
            import font61
            assert not args.vera
            font61.verify(deployed_text('raw/fleet/local/notes.config'))
        # Keep the worker on its usual libc. Route only the UI to the
        # instrumented store so that the data point still describes one PD.
        files['raw/fleet/local/ui61.lib.so'] = local / (args.allocator+'_libc') / 'worker_libc.lib.so'
        for key, old, replacement in [
                ('pkg/fleet/local/runtime', '  + rom worker_libc.lib.so\n',
                 '  + rom worker_libc.lib.so\n  + rom ui61.lib.so\n'),
                ('raw/manager/local/service.js', "'parent | label: worker_libc.lib.so'",
                 "ui?'parent | label: ui61.lib.so':'parent | label: worker_libc.lib.so'")]:
            src = deployed_text(key)
            assert src.count(old) == 1
            file = work / Path(key).name
            file.write_text(src.replace(old, replacement))
            files[key] = file
        sp.run(['tool/hid', 'check', files['pkg/fleet/local/runtime']], check=True)
    if args.native_control:
        # Atlas and the child normally share the blink_window ROM. Leave the
        # shell on the real renderer. Select a base-only probe in Fleet.
        program = Path(args.native_control).resolve(strict=True)
        deps = sp.check_output(['readelf', '-dW', program], text=True)
        assert re.findall(r'NEEDED.*?\[(.*?)\]', deps) == ['ld.lib.so']
        files['raw/fleet/local/native62'] = program
        for key, token, val in [
                ('pkg/fleet/local/runtime', '  + rom blink_window\n', '  + rom native62\n'),
                ('raw/manager/local/service.js', "ui?'blink_window':'js_service'", "ui?'native62':'js_service'")]:
            src = deployed_text(key)
            assert src.count(token) == 1
            dest = work / Path(key).name
            dest.write_text(src.replace(token, val))
            files[key] = dest
        sp.run(['tool/hid', 'check', files['pkg/fleet/local/runtime']], check=True)
    if args.bad_pack_size and not args.packs:
        raise ValueError('the negative ROM size test requires a native packs build')
    configs = []
    if args.rom_script or args.packs or args.vera or args.rows:
        configs.append('raw/fleet/local/notes.config')
    if args.packs:
        configs.append('raw/desktop_shell/local/desktop_shell.config')
    for config in configs:
        ui = config.endswith('/notes.config')
        src = deployed_text(config)
        if args.vera and ui:
            src, n = re.subn(r'(?m)^    \+ rom (?:Inter|Lato|DejaVu).*\n', '', src)
            assert n == 7 and 'Vera.ttf' in src and 'VeraMono.ttf' in src
        if args.rows and ui:
            assert src.startswith('config\n')
            src = src.replace('config\n', f'config | raster_rows: {args.rows}\n', 1)
        if args.packs:
            src = native_packs(src, window, args.bad_pack_size and ui)
        if args.rom_script and ui:
            import studio_rom
            content = deployed_text('raw/fleet/local/index.html')
            start, length = studio_rom.split(content)
            args.script = dict(offset=start, length=length, sha256=studio_rom.EXPECTED)
            head, rest = src.split('\n', 1)
            src = head + f' | script_offset: {start} | script_bytes: {length}\n' + rest
        files[config] = work / Path(config).name
        files[config].write_text(src)
        sp.run(['tool/hid', 'check', files[config]], check=True)
    return replace_files(files, work) if files else (base, {})


def trial(tag, pkg, zoom, case=None, views=None):
    mode = tag[0]
    target = local / tag
    target.mkdir()
    serial = target / 'boot.serial'
    tagname = 'try61' if args.play else 'probe61' + tag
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
        start = serial.stat().st_size
        inspection = op(op='inspect', id='tasks')
        assert inspection['state'] == 'ready'
        report = inspection['report']
        if args.series:
            # The last complete idle sample before the parent response is
            # associated with this checkpoint. This is not an atomic snapshot.
            end = serial.stat().st_size
            (target / (stage + '.offset')).write_text(str(end))
            (target / (stage + '.begin')).write_text(str(start))
        (target / (stage + '.report')).write_text(report)
        print(tag, stage, list(children(report)))
        screen('shot:' + tagname + stage)

    with tempfile.TemporaryDirectory(dir=target) as tmp:
        work = Path(tmp)
        if views:
            image, html = with_files(multiview.pages(views, here, studio, work), work)
        else:
            image, html = variant(mode, work, case)
        (target / 'inputs.json').write_text(json.dumps({
            'id': tag, 'html_override': html, 'view_sha256': digest(package['view'].encode()),
            'package_sha256': digest(json.dumps(package, sort_keys=True).encode())
        }, indent=2) + '\n')
        with serial.open('wb') as output:
            guest = sp.Popen(['flock', '-n', '/tmp/genode-fleet.lock', 'bash', ten / '03-boot.sh',
                              image, tagname, work / 'run.qcow2', '2', '12288', 'memfd',
                              '', args.play or 'none', '', 'fleet'], stdout=output, stderr=sp.STDOUT)
        try:
            wait('boot', lambda: 'Fleet ready packages=' in log() and 'DESK frame=1 ' in log())
            if views:
                return multiview.run(views, target, tagname, package, screen, op, log, wait, args.edit_six)
            if args.packs:
                assert 'DESK JS Blink native packs en-US ready' in log()
            op(op='install', package=package)
            op(op='start', id='tasks')
            if args.bad_pack_size:
                marker = 'local document: invalid resources ROM length'
                wait('invalid pack length', lambda: any('tasks_ui]' in s and marker in s
                                                       for s in log().splitlines()))
                assert 'tasks_ui] blink first frame' not in log()
                (target / 'rejection.txt').write_text(marker + '\n')
                return
            wait('worker', lambda: op(op='inspect', id='tasks')['state'] == 'ready')
            if args.packs:
                wait('native resources', lambda: 'tasks_ui] blink Blink native packs en-US ready' in log())
            if args.native_control:
                wait('native control', lambda: 'tasks_ui] NATIVE62 stage=callback ' in log())
                evidence('native')
                return
            if case == 'noscript' and not args.script_free:
                wait('context failure', lambda: 'local document: renderer startup' in log())
                assert 'Blink document did not create a script context' in log()
                return
            if case:
                wait('tile', lambda: 'tasks_ui] blink resized 952x1023' in log())
                screen('sendkey f12')
                evidence('static')
                return
            token = 'PROBE61 generation=' if html else r'Studio view tasks instance=\d+ version=\d+ generation='
            wait('initial state', lambda: re.search(token + r'0\b', log()))
            screen('sendkey f12')
            if args.play:
                print('Tasks ready. Monitor ../try61.sock, operator ../try61.operator.', flush=True)
                print('Close the QEMU window to discard this session.', flush=True)
                guest.wait()
                return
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
            if args.fill:
                # This service enforces a 100-item list. Sample each decade.
                # The log follows the synchronous update in Studio client.tsx.
                for n in range(2, 101):
                    reply = op(op='call', id='tasks', method='add', args=f'Check window {n}')
                    assert reply['value'] == n
                    commit = re.compile(token + str(n) + r'\b')
                    wait(f'row {n}', lambda: commit.search(log()))
                    if n in (10, 100):
                        evidence('rows' + str(n))
            if args.cycle:
                # The newest task is visible at either list length. Toggle
                # that row once for every update in the fill experiment.
                item = 100 if args.fill else 1
                for n in range(1, 101):
                    reply = op(op='call', id='tasks', method='toggle', args=item)
                    assert reply['value'] == item
                    commit = re.compile(token + str(item+n) + r'\b')
                    wait(f'toggle {n}', lambda: commit.search(log()))
                    # The first flip, its inverse and a complete sequence.
                    if n in (1, 2, 100):
                        evidence('toggle' + str(n))
                if getattr(args, 'recipe', {}).get('manual'):
                    assert 'tasks_ui] PRESS59 ' not in log()
                    screen('sendkey f6')
                    wait('F6 reclaim', lambda: 'tasks_ui] PRESS59 ' in log())
                    evidence('reclaimed')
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
    cli.add_argument('--play', choices=['gtk','sdl','none'], help='open Tasks on a disposable overlay of reduced/desktop.img')
    cli.add_argument('--zoom', action='store_true')
    cli.add_argument('--fill', action='store_true', help='grow the list to 100 items after the zoom test')
    cli.add_argument('--cycle', action='store_true', help='toggle the newest task 100 times after restore or fill')
    cli.add_argument('--keep-image', action='store_true',
                     help='retain the verified fresh pre-install image for interactive use')
    cli.add_argument('--edit-six', action='store_true', help='add a different task to each of six real windows')
    cli.add_argument('--views', action='store_true', help='one or more Atlas cases')
    cli.add_argument('--static', action='store_true', help='case names in documents.py')
    cli.add_argument('--series', help='new evidence subdirectory under sources/local')
    cli.add_argument('--window', help='build directory from 09-build.sh under sources/local')
    cli.add_argument('--bad-pack-size', action='store_true', help='exercise ROM bounds in the UI only')
    cli.add_argument('--allocator', choices=['metered', 'sliced', 'arena', 'reclaim', 'middle', 'plain', 'system', 'filemeter', 'fontrom', 'cleanfont'], help='UI-only storage control from 10-libc.py')
    cli.add_argument('--probe-libc', action='store_true', help='use the counters built by 10-libc.py')
    cli.add_argument('--vera', action='store_true', help='expose only the two Vera fonts to the app')
    cli.add_argument('--native-control', help='GENODE-062 base-only control ELF')
    cli.add_argument('--rows', type=int, help='maximum number of scratch rows with the band renderer')
    cli.add_argument('--script-free', action='store_true', help='exercise a renderer that accepts static HTML')
    cli.add_argument('cases', nargs='+')
    args = cli.parse_args()
    if args.play:
        if args.cases != ['A1'] or any(value for key,value in vars(args).items() if key not in ('cases','play')):
            cli.error('use --play DISPLAY A1 on its own')
        base = (local / 'reduced/desktop.img').resolve(strict=True)
        args.packs = True  # the saved reduced image uses the native pack configuration
        with tempfile.TemporaryDirectory(dir=local) as play:
            local = Path(play)
            trial('A1', pkg, False)
        raise SystemExit
    if (args.fill or args.cycle) and not (args.series and args.zoom and args.cases == ['A1']
                          and not (args.views or args.static or args.native_control or args.bad_pack_size)):
        cli.error('--fill and --cycle require one --series with --zoom A1')
    if args.keep_image and not (args.series and args.window and args.zoom and args.cases == ['A1']
                                and not (args.views or args.static or args.native_control or args.bad_pack_size)):
        cli.error('--keep-image requires a fresh --series --window and --zoom A1')
    if args.edit_six and not (args.series and args.views and args.cases == ['studio1']):
        cli.error('--edit-six requires a dedicated --series with --views studio1')
    args.packs = False
    args.rom_script = False
    if args.allocator and (not args.series or args.probe_libc or args.native_control):
        cli.error('--allocator requires a distinct UI series without other libc overrides')
    if args.bad_pack_size and (not args.window or args.cases != ['A1'] or args.views or args.zoom or args.static):
        cli.error('the negative test requires --window and A1')
    if args.native_control and (args.cases != ['A1'] or not args.series or args.window or args.probe_libc
                                or args.static or args.views or args.zoom or args.vera or args.rows):
        cli.error('--native-control runs as a dedicated --series with A1')
    if args.rows is not None and (not args.window or args.rows <= 0):
        cli.error('use --rows with a band-enabled --window and a positive row count')
    if args.script_free and not args.static:
        cli.error('--script-free requires --static')
    if not args.series and (args.window or args.probe_libc or args.vera or args.script_free):
        cli.error('experimental runs require a new --series')
    with tempfile.TemporaryDirectory(dir=local) as scratch:
        if args.series:
            if not re.fullmatch('[A-Za-z0-9_-]+', args.series):
                cli.error('expected a simple series name')
            series = local / args.series
            series.mkdir()
            base, overrides = prepare_series(args, Path(scratch))
            local = series
            (series / 'series.json').write_text(json.dumps(dict(options=vars(args), files=overrides), indent=2) + '\n')
        for tag in args.cases:
            if args.views:
                kind = tag.rstrip('0123456789')
                if kind not in multiview.MODES:
                    raise SystemExit('unknown view case')
                trial('V' + tag, pkg, False, views=kind)
                continue
            if args.static:
                if tag == 'noscript':
                    trial('Sempty', pkg, False, tag)
                    continue
                if tag not in CASES:
                    raise SystemExit('unknown static document')
                trial('H' + tag, pkg, False, tag)
                continue
            if not re.fullmatch('[ABCD][0-9]+', tag):
                raise SystemExit('expected a case letter followed by a run number')
            trial(tag, pkg, args.zoom)
        if args.keep_image:
            # QEMU wrote to a temporary overlay. Preserve the immutable
            # parent of this exact A1 launch only after the guest exits.
            assert base == Path(scratch) / 'sources/local/subset.img'
            os.link(base, series / 'desktop.img')
            print('retained image', series / 'desktop.img')
