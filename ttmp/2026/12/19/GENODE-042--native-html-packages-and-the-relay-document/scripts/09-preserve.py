#!/usr/bin/env python3
"""Preserve project disks which would otherwise lose a volatile backing file.
Run once from the GENODE-042 ticket before clearing historical scratch images.
Only operate on inactive overlays with the named experimental base images.
"""
import json, os, shutil, subprocess
from pathlib import Path

ticket=Path(__file__).resolve().parents[1]
archive=ticket/'sources/local/legacy'
permitted={Path('/dev/shm/genode18/notes-test.img')} | {
    Path('/dev/shm/genode21')/(name+'.img') for name in
    ('events27','live29','install28','studio','fixed29','edit24a','lab25a','store22b')}
os.umask(0o077)
archive.mkdir(exist_ok=True,parents=True)
def qemu(*args):
    return subprocess.check_output(['qemu-img',*args],text=True)
def info(p):
    return json.loads(qemu('info','--output=json',p))
for p in sorted(ticket.parents[1].glob('18/GENODE-*/sources/local/*.qcow2')):
    if p.is_symlink():continue
    data=info(p)
    if Path(data.get('backing-filename','')) not in permitted:continue
    if data['format']!='qcow2' or data.get('snapshots') or data['format-specific']['data'].get('bitmaps'):
        raise RuntimeError('manual review required for '+str(p))
    print('preserve',p.parents[2].name,p.name,data['backing-filename'],flush=True)
    dest=p.with_name(p.name+'.flatten')
    if dest.exists():raise FileExistsError(dest)
    qemu('convert','-c','-O','qcow2',p,dest)
    qemu('check',dest)
    qemu('compare',p,dest)
    assert 'backing-filename' not in info(dest)
    copy=archive/(p.parents[2].name.split('--')[0]+'-'+p.name+'.original')
    with p.open('rb') as src,copy.open('xb') as out:shutil.copyfileobj(src,out)
    os.replace(dest,p)
    print('verified',p.name,p.stat().st_size,flush=True)
print('complete',flush=True)
