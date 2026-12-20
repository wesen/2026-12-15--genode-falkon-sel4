#!/usr/bin/env python3
"""Reconcile images, per-PD charges and visual evidence across GENODE-061 experiments."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here / '16-ledger.py'))
children, fields, ui = (api[k] for k in ('children', 'fields', 'ui'))
out = api['out']
MiB = 1 << 20


def emit(topic, **data):
    if args.tap:
        print(json.dumps(dict(run=args.tap, type='startup61.' + topic, data=data), separators=(',', ':')))


def growth(name):
    path = out if name == 'original' else out / 'startup' / name
    base = json.loads((out / 'views.json').read_text())
    records = json.loads((path / 'views.json').read_text())
    for mode, group in records.items():
        if name != 'original':
            assert mode in ('split', 'studio')
        expected = base[mode]
        for key in ('html_override', 'view_sha256', 'package_sha256'):
            assert group[key] == expected[key]
        points = group['stages']
        assert [p['count'] for p in points] == [p['count'] for p in expected['stages']]
        if not args.tap:
            print(f'{name} / {mode}, MiB   N   Atlas   clients  workers  total UI   delta UI    WM   UI client caps')
        identities = {}
        for i, item in enumerate(points):
            n = item['count']
            reference = expected['stages'][i]
            assert item['tiles'] == reference['tiles'] and len(item['tiles']) == n
            if i == 4:
                png = path / 'screenshots' / (mode + '-4.png')
                assert hashlib.sha256(png.read_bytes()).hexdigest() == item['png']
            last = item['samples'][-1]
            shell, wm = last[1], last[3]
            workers = clients = caps = processes = 0
            for kid in children(item.get('report','')):
                assert identities.setdefault(kid[0], kid[:4]) == kid[:4]
                if kid[1] == 'blink_window':
                    clients += kid[4]
                    caps += kid[5]
                    processes += 1
                else:
                    assert kid[1] == 'js_service'
                    workers += kid[4]
            assert processes == (n if mode in ('split','studio') else 0)
            total = shell + clients
            if i == 0:
                empty = total
            if i == 1:
                single = total
            if i > 4:
                # The two teardown observations belong only to the shared controls.
                continue
            emit('growth', build=name, mode=mode, n=n, atlas=shell, wm=wm, windows=clients, workers=workers,
                 total=total, delta=total-empty, caps=caps, screen=int(item['screen']==reference['screen']))
            if not args.tap:
                print(f'{n:3d}'+''.join(f'{b/MiB:9.3f}' for b in
                      (shell, clients, workers, total, total-empty, wm))+f'{caps:6d}')
            if i == 4:
                assert n == 6
                slope = (total-single)/(n-1)
                emit('six', build=name, mode=mode, atlas=shell, windows=clients, workers=workers,
                     total=total, caps=caps, slope=round(slope))
                if not args.tap:
                    print(f'Incremental UI 1 to 6: {slope/MiB:.4f} MiB per view. '
                          f'Same six-tile frame: {item["screen"] == reference["screen"]}')


def visual(name):
    info = api['series'](name)
    control = api['series']('stockapp')
    ref = control['runs']['A1']
    for path, digest in control['files'].items():
        if path.endswith(('.pak','.dat')):
            assert info['files'][path] == digest, path
    for app, record in info['runs'].items():
        assert app.startswith('A')
        for k in ('html_override','view_sha256','package_sha256'):
            assert record['inputs'][k] == ref['inputs'][k]
        assert record['warnings']['weak_symbols'] == ref['warnings']['weak_symbols']
        assert record['warnings']['rejected'] == 0
        samples = record['checkpoints']
        assert samples.keys() == ref['checkpoints'].keys()
        amounts = {}
        for key, sample in samples.items():
            baseline = ref['checkpoints'][key]
            assert all(sample[k] == baseline[k] for k in ('interior','screen')), (name,app,key)
            view, worker = list(children(sample['report']))
            assert view[:4] == ['tasks_ui','blink_window','1','2']
            assert worker[:4] == ['tasks','js_service','1','1']
            amounts[key] = view[4]
        a, caps = ui(samples['after'])
        frames = [fields(row) for row in record['trace'] if row.startswith('PRESENT ')]
        assert [f['frame'] for f in frames] == list(range(1,len(frames)+1))
        # Derive the edit by its row profile, not by the varying frame number.
        edits = [f for f in frames if (f['first'],f['past'],f['rows']) == (15,184,111)]
        assert len(edits) <= 1
        paint = edits[0]['raster_us']+edits[0]['publish_us'] if edits else None
        if args.tap:
            emit('verified', build=name, doc=app, **amounts, caps=caps, matches=len(samples))
        else:
            print(f'{name:14} {app:3}'+''.join(f'{amounts[k]/MiB:9.3f}' for k in ('before','after','zoom','restore'))+
                  f'{caps:6} {len(samples)} full  {paint if paint is not None else "no sparse match"}')


def edited(names):
    reference = None
    for name in names:
        path = out / 'startup' / name
        group = json.loads((path/'views.json').read_text())['studio']
        stages, frame = group['stages'], group['edited']
        prev = stages[-1]
        assert prev['count'] == frame['count'] == frame['layers'] == 6
        assert len(set(frame['titles'])) == len(set(frame['tiles'])) == 6
        assert all(a != b for a, b in zip(frame['tiles'], prev['tiles']))
        assert hashlib.sha256((path/'screenshots/studio-5.png').read_bytes()).hexdigest() == frame['png']
        active = [s.split() for s in group['events']
                  if s.startswith('blink Studio view ') and s.endswith('generation=1')]
        assert {row[3] for row in active} == {'tasks','task1','task2','task3','task4','task5'}
        before, after = [list(children(p['report'])) for p in (prev,frame)]
        assert len(after) == 12
        assert {k[0]:k[:4] for k in before} == {k[0]:k[:4] for k in after}
        sample = (group['package_sha256'],group['html_override'],frame['titles'],prev['screen'],frame['screen'],frame['tiles'])
        if reference is None:
            reference = sample
        assert sample == reference, (name, 'edited evidence differs')
        for stage, shot, kids in (('ready',prev,before), ('edited',frame,after)):
            uis = [k for k in kids if k[1]=='blink_window']
            assert len(uis) == 6
            clients = sum(k[4] for k in uis)
            workers = sum(k[4] for k in kids if k[1]=='js_service')
            atlas = shot['samples'][-1][1]
            caps = sum(k[5] for k in uis)
            if args.tap:
                emit('edited', build=name, phase=stage, atlas=atlas, windows=clients, workers=workers,
                     total=atlas+clients, caps=caps, mean=round(clients/6))
            else:
                print(f'{name:14} {stage:6}', 'MiB, Atlas / windows / per window / workers / Atlas + windows',
                      *(f'{n/MiB:.3f}' for n in (atlas,clients,clients/6,workers,atlas+clients)),
                      'UI client caps',caps,'screen',shot['screen'][:12])


def filled(names):
    reference = None
    for name in names:
        run = api['series'](name)['runs']['A1']
        chk = run['checkpoints']
        rows = run['fill']
        assert rows['generations'] == list(range(101))
        marks = [(1, chk['restore']), (10, rows['rows10']), (100, rows['rows100'])]
        screens = (run['inputs'], [(k, point['screen'], point['interior']) for k,point in marks])
        if reference is None:
            reference = screens
        assert screens == reference, name
        assert len({p['screen'] for k,p in marks}) == len(marks)
        if not args.tap:
            print(name, 'rows / client MiB / worker MiB / UI caps / screen')
        for n, point in marks:
            client, worker = list(children(point['report']))
            assert client[:4] == ['tasks_ui','blink_window','1','2']
            assert worker[:4] == ['tasks','js_service','1','1']
            if args.tap:
                emit('list',build=name,items=n,PD=client[4],worker=worker[4],caps=client[5])
            else:
                print(f'  {n:3d} {client[4]/MiB:8.3f} {worker[4]/MiB:8.3f} {client[5]:4}',point['screen'][:12])


def simple(name):
    """The initial C/D fixture archived the complete QEMU PNG at both states."""
    from PIL import Image
    controls = {r['id']:r for r in json.loads((out/'trials.json').read_text())}
    source = api['series'](name)
    if not args.tap:
        print('series         doc         stock KiB  UI KiB  caps    reduction KiB  matched frames')
    for tag, run in source['runs'].items():
        points = run['checkpoints']
        if tag.startswith('H'):
            item = api['series']('stock')['runs'][tag]
            ctrl = item['checkpoints']
            label = 'static'
            if not source['options'].get('script_free'):
                assert run['inputs'] == item['inputs']
            assert points[label]['screen'] == ctrl[label]['screen']
            assert points[label]['interior'] == ctrl[label]['interior']
            count = 1
        else:
            assert tag in ('D1','C1')
            trial = controls[tag]
            for k, v in run['inputs'].items():
                assert v == trial[k], (tag,k)
            ctrl = trial['samples']
            label = 'after'
            count = 0
            for stage in ('before','after'):
                path = out / 'screenshots' / (tag+'-'+stage+'.png')
                assert hashlib.sha256(path.read_bytes()).hexdigest() == ctrl[stage]['screen_sha256']
                with Image.open(path) as img:
                    assert hashlib.sha256(img.convert('RGB').tobytes()).hexdigest() == points[stage]['screen']
                count += 1
            if 'restore' in points:
                assert points['restore']['screen'] == points['after']['screen']
        charge, caps = ui(points[label])
        base = ui(ctrl[label])[0]
        assert run['warnings']['rejected'] == 0
        if not args.tap:
            print(f'{name:14} {tag:10} {base//1024:10} {charge//1024:7} {caps:5} {(base-charge)//1024:16} {count:4}')
        emit('small', build=name, doc=tag, stock=base, charge=charge, saved=base-charge, caps=caps, matches=count)


def balance(name):
    total = runpy.run_path(str(here / '26-results.py'))['total']
    for tag, run in api['series'](name)['runs'].items():
        cuts = api['stages'](run)
        assert cuts[0]['stage']=='loaded'
        entry = cuts[0]['used']
        phase = 'static' if tag.startswith('H') else 'after'
        chk = run['checkpoints'][phase]
        c = [r for r in cuts if r['stage']=='idle'][chk['idle']-1]
        assert ui(chk)[0] == c['used'] and c['direct'] <= c['anon']
        assert c['objects'] <= c['chunks'] <= c['heap']
        assert c.get('js',{}).get('pd',c['used']) == c['used']
        residual = c['used'] - entry - sum(total(c).values())
        assert 0 <= residual
        values = dict(PD=c['used'],entry=entry,heap=c['heap'],anon=c['anon'],stacks=c['stacks'],
                      PA=c['pa'],code=c['code'],V8data=c.get('data',0),pixels=c['raster'],other=residual)
        assert sum(values.values()) == 2*c['used']
        js = c.get('js',{}).get('used')
        if args.tap:
            emit('balance',build=name,doc=tag,caps=ui(chk)[1],chunks=c['chunks'],**values)
        else:
            print(f'{name:13} {tag:8}'+''.join(f'{n//1024:7d}' for n in values.values())+
                  f" {c['chunks']/1024:8.1f}"+(f' {js/1024:8.1f}' if js is not None else '        -'))


def internal(name):
    total = runpy.run_path(str(here / '26-results.py'))['total']
    for tag, run in api['series'](name)['runs'].items():
        control = api['series']('traceapp')['runs'].get(tag)
        if control:
            assert control['inputs'] == run['inputs']
            for label, sample in run['checkpoints'].items():
                assert sample['screen'] == control['checkpoints'][label]['screen']
        internal = [fields(row) for row in run['trace'] if row.startswith('INTERNAL61 stage=idle ')]
        cuts = api['stages'](run)
        entry = cuts[0]['used']
        idle = [c for c in cuts if c['stage']=='idle']
        chk = run['checkpoints']['after']
        i = chk['idle'] - 1
        c, libc = idle[i], internal[i]
        assert c['used'] == ui(chk)[0]
        residual = c['used'] - entry - sum(total(c).values())
        assert residual >= libc['bytes'] >= libc['largest']
        print(name,tag, 'KiB: remaining after first accounting',residual//1024,
              'libc internal heap',libc['bytes']//1024, 'regions',libc['regions'],
              'largest KiB',libc['largest']//1024,'left',(residual-libc['bytes'])//1024)


def fonts(name):
    # Keep the probe out of the small controls being used as baselines.
    # The file-pool backing counter and individual file lengths need not agree.
    total = runpy.run_path(str(here / '26-results.py'))['total']
    allowed = runpy.run_path(str(here / 'font61.py'))['FONTS']
    info = api['series'](name)
    use_rom = info['options']['allocator']=='fontrom'
    assert use_rom or info['options']['allocator']=='filemeter'
    for tag, run in info['runs'].items():
        cuts = api['stages'](run)
        stage = 'static' if tag.startswith('H') else 'after'
        chk = run['checkpoints'][stage]
        c = [cut for cut in cuts if cut['stage']=='idle'][chk['idle']-1]
        assert c['used'] == ui(chk)[0]
        if tag == 'A1':
            other = api['series']('stockapp')['runs'][tag]
            assert run['inputs'] == other['inputs']
            for key, sample in run['checkpoints'].items():
                assert sample['screen'] == other['checkpoints'][key]['screen']
        k, seen, expanded = 0, [], []
        for line in run['trace']:
            if line.startswith('FILE61 '):
                file = line.split()[1].split('=')[1]
                f = fields(line)
                if f['borrow']:
                    assert use_rom and file in ['/fonts/'+font for font in allowed]
                    assert f['private'] == f['read'] == 1 and f['offset'] == 0
                seen.append((file, f))
            if line.startswith('FPOOL61 '):
                expanded.append(fields(line)['bytes'])
            if line.startswith('INTERNAL61 stage=idle '):
                k += 1
                if k == chk['idle']:
                    inside = fields(line)
                    break
        assert k == chk['idle']
        assert inside['pool'] == sum(expanded)
        entry = cuts[0]['used']
        residual = c['used'] - entry - sum(total(c).values())
        rest = residual-inside['bytes']-inside['pool']
        assert rest >= 0
        requests = [f for file, f in seen if file.startswith('/fonts/')]
        borrowed = [f for f in requests if f['borrow']]
        if not args.tap:
            print(f'{name} {tag} KiB: PD {c["used"]//1024} before {residual//1024} '
                  f'kernel {inside["bytes"]//1024} file pool {inside["pool"]//1024} '
                  f'left {rest//1024} mapping calls {len(seen)} fonts {len(requests)} borrowed {len(borrowed)}')
            print('  pool expansion KiB', [n//1024 for n in expanded])
            for path, f in seen:
                print(f'  {path} {f["length"]} bytes offset {f["offset"]} '
                      f'read-only {f["read"]} private {f["private"]} borrow {f["borrow"]}')
        emit('files',build=name,doc=tag,PD=c['used'],kernel=inside['bytes'],pool=inside['pool'],
             left=rest,fonts=len(requests),borrowed=len(borrowed),caps=ui(chk)[1])


def audit(name):
    for tag, run in api['series'](name)['runs'].items():
        cuts = [c for c in api['stages'](run) if c['stage']=='idle']
        for label, point in run['checkpoints'].items():
            last = point.get('idle')
            if not last:
                continue
            start = point.get('idle_at_request')
            print(f'{name}/{tag} {label} parent={ui(point)[0]} idle at request={start} at response={last}')
            for i in range(max(1,(start or last)-1),last+1):
                c = cuts[i-1]
                stats = c.get('js', {})
                print(' ', i, 'child', c['used'], 'V8 sample PD',stats.get('pd'),
                      'PA',c.get('pa'),'anon',c['anon'],'diff',ui(point)[0]-c['used'])


def young(name):
    detail = runpy.run_path(str(here / '28-detail.py'))['detail']
    info = api['series'](name)
    recipe = info['options']['recipe']
    pages = recipe.get('young_pages') or 4  # x86-64 control observed at 1 MiB
    for tag, run in info['runs'].items():
        # Workloads with a main world, no forced collection during the four snapshots.
        assert tag in ('A1','C1','D1') and not recipe['pressure']
        if not args.tap:
            print(f'{name}/{tag}: initial {pages} V8 page(s) per semispace. Sizes in KiB.')
            print('checkpoint      PD    capacity young used old used  JS used  anon  native')
        for stage in ('before', 'after', 'zoom', 'restore'):
            c, _, _, _, spaces, _, _ = detail(run, stage)
            new = spaces['new_space']
            old = spaces['old_space']
            assert new['used'] <= new['capacity']
            if not args.tap:
                print(f'{stage:10} {c["used"]/1024:7.0f} {new["capacity"]/1024:9.0f} '
                      f'{new["used"]/1024:10.1f} {old["used"]/1024:8.1f} {c["js"]["used"]/1024:8.1f} '
                      f'{c["anon"]/1024:5.0f} {c.get("data",0)/1024:7.0f}')
            emit('young',build=name,doc=tag,stage=stage,PD=c['used'],initial=pages*(1<<18),
                 capacity=new['capacity'],live=new['used'],old=old['used'],js=c['js']['used'],
                 anon=c['anon'],native=c.get('data',0))


def transition(name):
    run = api['series'](name)['runs']['A1']
    assert set(run['checkpoints']) == {'before','after','zoom','restore'}
    cycle = run['cycle']
    n = 100 if 'fill' in run else 1
    assert cycle['generations'] == list(range(n,n+101))
    initial = run['fill']['rows100'] if n==100 else run['checkpoints']['restore']
    assert initial['screen'] != cycle['toggle1']['screen']
    assert cycle['toggle1']['screen'] != cycle['toggle2']['screen']
    assert cycle['toggle2']['screen'] == cycle['toggle100']['screen']
    restored = initial['screen'] == cycle['toggle100']['screen']
    if api['series'](name)['options']['recipe'].get('schedule'):
        assert restored
    print(name, 'tasks', n, 'input and final screen identical', restored)
    for stage, point in [('initial',initial), *[(key,cycle[key]) for key in ('toggle1','toggle2','toggle100','reclaimed') if key in cycle]]:
        view, worker = list(children(point['report']))
        assert view[:4] == ['tasks_ui','blink_window','1','2']
        assert worker[:4] == ['tasks','js_service','1','1']
        print(f'  {stage:10} UI {view[4]/MiB:6.3f} MiB worker {worker[4]/MiB:6.3f} MiB {view[5]:3} UI caps',point['screen'][:12])


def cycle(name):
    """The same worker updates the UI, with a fixed task count during all toggles."""
    detail = runpy.run_path(str(here / '28-detail.py'))['detail']
    run = api['series'](name)['runs']['A1']
    toggle = run['cycle']
    checkpoints = [('restore', 1, 0)]
    n = 100 if 'fill' in run else 1
    if n == 100:
        checkpoints.extend([('rows10',10,0),('rows100',100,0)])
    assert toggle['generations'] == list(range(n,n+101))
    assert toggle['toggle2']['screen'] == toggle['toggle100']['screen']
    assert toggle['toggle1']['screen'] != toggle['toggle2']['screen']
    checkpoints.extend([('toggle'+str(k),n,k) for k in (1,2,100)])
    if 'reclaimed' in toggle:
        checkpoints.append(('reclaimed',n,100))
    if not args.tap:
        print(name,'KiB. V8 and Blink heaps are nested. PA is Genode backing.')
        print('stage          PD    anon      PA  malloc  stacks    code  JSused  JSphys CppUsed CppPhys  caps   RGB')
    for label, items, turns in checkpoints:
        point = next(run[group][label] for group in ('checkpoints','fill','cycle') if label in run.get(group,{}))
        view, worker = list(children(point['report']))
        assert view[:4] == ['tasks_ui','blink_window','1','2']
        assert worker[:4] == ['tasks','js_service','1','1']
        c, _, _, cpp, _, _, _ = detail(run, label)
        js = c['js']
        row = dict(PD=c['used'],anon=c['anon'],PA=c['pa'],heap=c['heap'],stacks=c['stacks'],
                   code=c['code'],JS=js['used'],JSphysical=js['physical'],cpp=cpp['used'],cppPhysical=cpp['physical'])
        if not args.tap:
            print(f'{label:10}'+''.join(f'{n/1024:8.0f}' for n in row.values())+f" {view[5]:5}  "+point['screen'][:12])
        emit('cycle',build=name,stage=label,items=items,flips=turns,caps=view[5],worker=worker[4],**row)
    if 'reclaimed' in toggle and not args.tap:
        pressure(name)


def pressure(name):
    for app, run in api['series'](name)['runs'].items():
        points = {}
        for line in run['trace']:
            if line.startswith('JSHEAP '):
                phase = line.split()[1]
                if phase in ('before','collect','purge'):
                    assert phase not in points
                    points[phase] = fields(line)
        costs = [fields(line) for line in run['trace'] if line.startswith('PRESS59 ')]
        assert len(costs) == 1 and list(points) == ['before','collect','purge'], (app,points.keys())
        before, gc, purge = points.values()
        label = 'static' if app.startswith('H') else 'after'
        settled = ui(run.get('cycle', {}).get('reclaimed', run['checkpoints'][label]))[0]
        print(name, app, 'before, after GC, after PA purge, settled KiB',
              *(v//1024 for v in (before['pd'],gc['pd'],purge['pd'],settled)),
              'JS used bytes',before['used'],gc['used'],purge['used'],costs[0])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--tap')
    cli.add_argument('check', choices=['growth','visual','pressure','audit','edited','simple','balance','internal','fonts','filled','young','cycle','transition'])
    cli.add_argument('series', nargs='+')
    args = cli.parse_args()
    if not __debug__:
        cli.error("run without -O for checks")
    if args.tap and args.check in ('audit','pressure','internal','transition'):
        cli.error('use the local report for this check')
    if not args.tap and args.check == 'visual':
        print('series         ID    before    after     zoom  restore  caps RGB    111-row edit, microseconds')
    if args.check == 'balance' and not args.tap:
        print('All values in KiB. Rounded malloc chunks and JS used are nested counters.')
        print('build         doc          PD  entry   heap   anon stacks     PA   code V8data pixels  other   chunks  JS used')
    if args.check == 'filled':
        filled(args.series)
        raise SystemExit
    if args.check == 'edited':
        edited(args.series)
        raise SystemExit
    for series in args.series:
        {'growth':growth,'visual':visual,'pressure':pressure,'audit':audit,'simple':simple,'balance':balance,'internal':internal,'fonts':fonts,'young':young,'cycle':cycle,'transition':transition}[args.check](series)
