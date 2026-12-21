#!/usr/bin/env python3
"""Exercise the actual shell and a mix of service, Studio and local document roles."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

ticket=Path(__file__).resolve().parents[1]
local=ticket/'sources/local'
ten=next(ticket.parents[1].glob('17/GENODE-010--*'))/'scripts'
monitor=next(ticket.parents[1].glob('17/GENODE-006--*'))/'scripts/04-monitor.py'
studio=Path('repos/gems/experiments/workspace/studio').resolve()
sys.path[:0]=[str(studio),str(ten/'10-serial')]
from deploy import build_package, exchange
from fleet_db import children

cli=ArgumentParser(description=__doc__)
cli.add_argument('name')
cli.add_argument('--image',type=Path,default=local/'desktop.img')
cli.add_argument('--reference',action='store_true')
args=cli.parse_args()
target=local/args.name
target.mkdir()
logfile=target/'boot.serial'
name='fleet63'
socket='../'+name+'.operator'
for path in (socket,'../'+name+'.sock'):
    assert not Path(path).exists(),path
profiles=['tasks','indexer','notebook','files','monitor','console','desktop_notes']
packages={app:build_package(studio/'apps'/app,quiet=True) for app in profiles[:-1]}
packages['desktop_notes']=json.loads(Path('build/fleet-documents/desktop_notes.json').read_text())
views=[p for p in profiles if packages[p]['window']]
assert len(views)==6

def text():
    return logfile.read_text(errors='replace')

def call(op,**fields):
    reply,_=exchange(socket,dict(op=op,**fields))
    if isinstance(reply,dict) and 'error' in reply:
        raise RuntimeError(f'{op} {fields.get("id")}: {reply["error"]}')
    return reply

def wait(label,done):
    # Same operator deadline and polling interval as GENODE-061.
    deadline=time.monotonic()+100
    while guest.poll() is None and time.monotonic()<deadline:
        if done():
            return
        time.sleep(0.3)
    raise RuntimeError(f'timed out waiting for {label}, exit={guest.poll()}')

def screen(action):
    sp.run([sys.executable,'-B',monitor,'--frames',target,name,action],check=True)

def capture(label):
    time.sleep(12)  # Match the Tasks settling interval.
    report=call('inspect',id='tasks')['report']
    (target/(label+'.report')).write_text(report)
    state={row[0]:row[4:] for row in children(report)}
    print(label,state)
    screen('shot:'+label)
    return state

with tempfile.TemporaryDirectory(dir=target) as tmp:
    with logfile.open('wb') as out:
        guest=sp.Popen(['flock','-n','/tmp/genode-fleet.lock','bash',ten/'03-boot.sh',
                        args.image.resolve(strict=True),name,Path(tmp)/'overlay.qcow2',
                        '2','12288','memfd','','none','','fleet'],stdout=out,stderr=sp.STDOUT)
    try:
        wait('Tiles',lambda:'Fleet ready packages=' in text() and 'Tiles ready' in text())
        screen('sendkey f12')
        for app in profiles:
            print('install',app)
            call('install',package=packages[app])
            call('start',id=app)
            wait(app,lambda:call('inspect',id=app)['state']=='ready')
            if app=='desktop_notes':
                wait('notes document',lambda:'Notes ready total=' in text())
            elif app in views:
                wait(app+' view',lambda:'Studio view '+app+' instance=' in text())
            if app=='tasks':
                assert call('call',id=app,method='add',args='Build the desktop')['value']==1
                capture('first')
        assert call('call',id='tasks',method='size',args=None)['value']==1
        live=capture('tiles')
        assert set(live)==set(profiles)|{x+'_ui' for x in views}
        for shell in ('Atlas','Tiles'):
            begin=len(text())
            screen('sendkey meta_l-w')
            wait(shell,lambda:shell+' ready' in text()[begin:])
            result=capture('atlas' if shell=='Atlas' else 'restored')
            assert set(live)==set(result)
            assert call('call',id='tasks',method='size',args=None)['value']==1
        if not args.reference:
            for view in views:
                ran=view+'_ui] blink Studio ran the external source in the main world' in text()
                assert ran==(view!='desktop_notes'),view
        assert 'Notes operation failed' not in text()
        assert 'notebook request refused' not in text()
        print('two shell switches, saved task and independent Notes verified')
    finally:
        if guest.poll() is None:
            screen('quit')
        guest.wait()
    assert guest.returncode==0
