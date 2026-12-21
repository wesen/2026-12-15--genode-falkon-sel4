#!/usr/bin/env python3
"""Start an empty Fleet desktop with Web A in a disposable overlay. Run under tmux."""
from argparse import ArgumentParser
from pathlib import Path
import runpy, subprocess, sys, tempfile, time, os, signal
s=Path(__file__).resolve().parent
local=s.parent/'sources/local'
ten=next(s.parents[2].glob('17/GENODE-010--*'))/'scripts'
op=runpy.run_path(str(s/'11-operator.py'))['send']
p=ArgumentParser(description=__doc__)
p.add_argument('url',nargs='?',default='https://www.amazon.com/')
p.add_argument('--image',type=Path,default=local/'desktop.img')
p.add_argument('--display',choices=['gtk','sdl','none'],default='gtk')
p.add_argument('--verify',action='store_true',help='wait for the first committed HTTP document, then shut down')
args=p.parse_args()
name='tabs'+str(os.getpid())
def monitor(*actions):
    subprocess.run(['bash',s/'03-guest.sh',name,*actions],check=True)
def wait_for(message,predicate):
    until=time.monotonic()+100
    while guest.poll() is None and time.monotonic()<until:
        if predicate():return
        time.sleep(.5)
    raise RuntimeError('Timed out waiting for '+message+', guest exit '+str(guest.poll()))
def done(*args):
    raise SystemExit(0)
with tempfile.TemporaryDirectory(dir=local,prefix=name) as temp:
    log=Path(temp)/'console.log'
    print('Disposable guest',name,'console',log,flush=True)
    with log.open('wb') as out:
        guest=subprocess.Popen(['flock','-n','-F','/tmp/genode-fleet.lock','bash',
             ten/'03-boot.sh',args.image.resolve(strict=True),name,Path(temp)/'disk.qcow2',
             '2','16384','memfd','',args.display,'','fleet'],stdout=out,stderr=subprocess.STDOUT)
    try:
        signal.signal(signal.SIGTERM,done)
        def seen(value):return value in log.read_text(errors='replace')
        wait_for('manager and shell',lambda:seen('Fleet ready packages=') and seen('Tiles ready'))
        monitor('sendkey f12','wait:1','sendkey meta_l-w')
        wait_for('Atlas',lambda:seen('Atlas ready'))
        op(name,'start',id='web_a',url=args.url)
        print('Web A launched. Open Web B from Atlas. Close QEMU to discard both profiles.',flush=True)
        if args.verify:
            def committed():
                page=op(name,'inspect',id='web_a')['browser']
                return page.get('frame') and page.get('http')
            wait_for('first page',committed)
            print('PASS Web A committed a document and delivered a frame',flush=True)
        else:
            raise SystemExit(guest.wait())
    except Exception:
        print(log.read_text(errors='replace')[-1400:],file=sys.stderr)
        raise
    finally:
        if guest.poll() is None:
            try:monitor('quit')
            except Exception:guest.terminate()
            guest.wait(timeout=30)
