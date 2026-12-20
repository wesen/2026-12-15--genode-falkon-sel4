#!/usr/bin/env python3
"""One-off local review for 19 December. Print the candidate list unless passed the reviewed list.
Do not run during a build or guest. Keep the generated lists in sources/local.
"""
from pathlib import Path
import json,sys,subprocess,shutil
from collections import Counter
here=Path(__file__).resolve().parent
local=here.parent/'sources/local'
project=here.parents[5]
lab=Path('/home/manuel/code/others/sculpt-lab')
assert project.name=='2026-12-15--genode-falkon-sel4' and Path.cwd()==lab/'source'
assert shutil.rmtree.avoids_symlink_attacks
paths={}
def add(p,reason):
    if p.is_symlink() or not p.exists():return
    assert p.is_absolute() and p.resolve()==p and (lab in p.parents or project in p.parents)
    assert '.git' not in p.parts and 'atlas-tiling' not in p.parts
    if p.is_dir():
        assert not next(p.rglob('.git'),None),p
    else:assert p.is_file()
    paths[p]=reason

# Explicit generated trees. Keep the packaged Qt binaries, SDK, prepared sources and toolchains.
main=lab/'source'
add(main/'depot/cproc/bin/x86_64/qt6_webengine/2026-10-27-a.build','Qt build')
for prefix in ['genode-26.10','html-control','source']:
    for arch in ['hw','x86_64']:
        for folder in ['app','var','debug','bin']:
            add(lab/prefix/'build'/arch/folder,'Genode outputs')
build=main/'build'
for folder in ['clean16/build/blink/out','headless-lab/out','native-blink-probe/out',
               'blink-core-audit/out','blink-renderer-try/out','blink/out','blink/window.map',
               'blink/shell.map','native-v8/out','blink-link/window.map']:
    add(build/folder,'Chromium outputs')
for name in ['browser','wb02','wb03','wb04','observed','heap']:
    add(build/'headless-lab/early'/(name+'-depot')/'lab/bin','browser proofs')
for name in ['mojo-renderer','js-services','split-browser']:
    for folder in ['abi','app','var','debug','bin','test']:
        add(build/name/'x86_64'/folder,'component outputs')

keep={'desk-hw.img','desk-budget.img','desk-observed.img','desk-grow14.qcow2',
      'atlas-hw.img','notes-hw.img','atlas-usb-uefi.img','sculpt-falkon-hw.img',
      'sculpt-falkon-sel4.img','sculpt-21-10.img','sculpt-26-10.img',
      'fleet55.img','desk36.img','shared.img','desktop.qcow2','release.img'}
def disk(p):
    if p.name in keep or p.name.endswith('.desktop.qcow2'):return
    add(p,'guest disk')
    add(p.with_name(p.name+'.sha256'),'disk checksum')
disks=[]
for pattern in ('*.img','*.qcow2'):
    disks.extend(lab.glob(pattern))
    for folder in (project/'ttmp/2026/12').glob('*/GENODE-0*/sources/local'):
        if int(folder.parents[1].name.split('--')[0].split('-')[1])>59:continue
        disks.extend(folder.rglob(pattern))
for p in disks:
    if p.is_symlink():continue
    if 'check' in p.parts or '.git' in p.parts:continue
    disk(p)
for p in disks:
    if p.name.endswith('.qcow2') and p not in paths:
        chain=json.loads(subprocess.check_output(['qemu-img','info','--backing-chain','--output=json',p]))
        for link in chain:
            f=Path(link['filename']).resolve()
            paths.pop(f,None)
            paths.pop(f.with_name(f.name+'.sha256'),None)

# Saved inventory from 20-inventory.sh. Restrict this batch to large named artifacts.
for row in (local/'large-files.tsv').read_text().splitlines():
    p=Path(row.split('\t',1)[1])
    if not p.is_relative_to(project/'ttmp/2026/12') or '/sources/local/' not in str(p):continue
    short=p.relative_to(project/'ttmp/2026/12')
    if int(short.parts[1].split('--')[0].split('-')[1])>59:continue
    if p.name in ('fs','control.volume') or p.suffix=='.ext2':add(p,'extracted volume')
    if p.suffix in ('.map','.blink_window','.elf','.stripped') or p.name in (
            'original','release52.bin','blink_window','blink_window.debug','sculpt_manager','sculpt_manager.debug','image-hw.elf.gz'):
        add(p,'ticket binaries')
    if p.name=='renderer' and p.parent==local/'routing':add(p,'ticket binaries')
# The replay script can rebuild the comparison set. Retain collected data, source overlays and reports.
for p in [*local.glob('*.o'),*local.glob('*.a')]:add(p,'ticket binaries')
tracked=set()
for repo in [project,main,lab/'html-control',lab/'genode-26.10']:
    tracked.update(repo/name for name in subprocess.check_output(['git','-C',repo,'ls-files','-z']).decode().split('\0') if name)
for path in tracked:
    assert path not in paths and not any(parent in paths for parent in path.parents),path
items={str(p):[reason,p.stat().st_ino,p.stat().st_mtime_ns] for p,reason in sorted(paths.items())}
if len(sys.argv)==1:
    print(json.dumps(items,indent=1))
    sys.exit()
assert sys.argv[1:]==['--apply-reviewed']
assert items==json.loads((local/'reviewed.json').read_text())
assert subprocess.run(['pgrep','-x','qemu-system-x86|cc1plus|ninja|make|ld.lld'],stdout=subprocess.DEVNULL).returncode==1
before=shutil.disk_usage(lab).free
for p in paths:
    if p.is_dir():shutil.rmtree(p)
    else:p.unlink()
for p in disks:
    if p.exists() and p.suffix=='.qcow2':
        subprocess.check_call(['qemu-img','info','--backing-chain',p],stdout=subprocess.DEVNULL)
print(Counter(paths.values()))
print('Available bytes before and after',before,shutil.disk_usage(lab).free)
