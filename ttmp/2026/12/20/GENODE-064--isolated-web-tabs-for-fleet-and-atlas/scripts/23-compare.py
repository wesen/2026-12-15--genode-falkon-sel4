#!/usr/bin/env python3
"""Put GENODE-009's single-process control into a private copy of the known Fleet disk."""
from pathlib import Path
import hashlib, json, re, subprocess as sp, sys

l = Path(__file__).resolve().parents[1]/'sources/local'
src = Path(sys.argv[1]).resolve()
old = src/'depot/lab'
exe = Path('depot/lab/bin/x86_64/web_browser/local/web_browser')
work = l/'comparison'
work.mkdir(exist_ok=True)
config = (old/'raw/web_browser/local/web_browser.config').read_text().splitlines()
assert config[0]=='config' and config[-1]=='-'
role = ['+ start @slot@_ui | version: @epoch@ | ram: 2048M | caps: 4096',
        '  + binary web_browser','  + config']
role += ['    '+line for line in config[1:-1]]
role += ['  + route']
role += ['    + service '+service+' | + parent' for service in ['PD','CPU','RM','LOG','Timer','Rtc','Gui']]
role += ['    + service Nic | + parent | label: outbound']
pkg = old/'pkg/web_browser/local'
files = set(re.findall(r'^  \+ rom (\S+)$',(pkg/'runtime').read_text(),re.M))
files.remove('web_browser.config')
files.add('ld.lib.so')
for name in sorted(files):
    kind='unscoped_label' if name in ['web_browser','ld.lib.so'] else 'label'
    asset='web-fonts.conf' if name=='fonts.conf' else name
    role.append('    + service ROM | '+kind+': '+name+' | + parent | label: '+asset)
source='\n'.join(role)
check=work/'single.hid'
check.write_text('config\n'+source.replace('@slot@','web_a').replace('@epoch@','1')+'\n-\n')
sp.run(['tool/hid','check',check],check=True)
service=Path('depot/lab/raw/manager/local/service.js')
manager=(work/'service.js')
script,n=re.subn('^const browserPair=.*$',lambda m:'const browserPair='+json.dumps(source),service.read_text(),flags=re.M)
assert n==1
manager.write_text(script)
sp.run(['node','--check',manager],check=True)
runtime=Path('depot/lab/pkg/fleet/local/runtime')
archives=runtime.parent/'archives'
extra='cproc/src/vfs_qtwebengine_shm/2026-10-22'
(work/'archives').write_text(archives.read_text()+extra+'\n')
extra_rom=['start.html','start.js','vfs_qtwebengine_shm.lib.so']
(work/'runtime').write_text(runtime.read_text().removesuffix('-\n')+''.join('  + rom '+f+'\n' for f in extra_rom)+'-\n')
sp.run(['tool/hid','check',work/'runtime'],check=True)
plugin=Path('depot')/extra.replace('/src/','/bin/x86_64/')/extra_rom[-1]
raw=Path('depot/lab/raw/web_tabs/local')
inputs={exe:src/exe,service:manager,runtime:work/'runtime',archives:work/'archives',plugin:plugin}
for name in extra_rom[:2]+['headless_lib_data.pak','headless_lib_strings.pak']:
    inputs[raw/name]=old/'raw/web_browser/local'/name
assert b'single process, temporary profile' in (src/exe).read_bytes()
for f in [src/exe,plugin]:
    deps=sp.check_output(['readelf','-d',f],text=True)
    assert 'libQt' not in deps
    print(f.name,[i.split('[')[1].split(']')[0] for i in deps.splitlines() if 'NEEDED' in i])
image=l/'early.img'
target=l/'single.img'
sector=sp.check_output(['sgdisk','-i','3',image],text=True)
start=int(re.search('First sector: ([0-9]+)',sector)[1])*512
length=int(re.search('Partition size: ([0-9]+)',sector)[1])*512
volume=work/'volume'
sp.run(['dd','if='+str(image),'of='+str(volume),'bs=1M','iflag=skip_bytes,count_bytes',
        'skip='+str(start),'count='+str(length),'conv=sparse','status=none'],check=True)
commands=['mkdir /'+str(plugin.parent.parent),'mkdir /'+str(plugin.parent)]
for dest,path in inputs.items():
    assert path.is_file()
    if path!=plugin and dest.name not in extra_rom:commands.append('rm /'+str(dest))
    commands.append('write '+str(path)+' /'+str(dest))
sp.run(['debugfs','-w','-f','-',volume],input='\n'.join(commands)+'\n',text=True,check=True,stdout=sp.DEVNULL)
for dest,path in inputs.items():
    with sp.Popen(['debugfs','-R','cat /'+str(dest),volume],stdout=sp.PIPE,stderr=sp.DEVNULL) as cmd:
        sha=hashlib.file_digest(cmd.stdout,'sha256').hexdigest()
    with path.open('rb') as data:assert sha==hashlib.file_digest(data,'sha256').hexdigest()
    print(sha,dest)
sp.run(['e2fsck','-fn',volume],check=True)
sp.run(['cp','--sparse=always',image,target],check=True)
sp.run(['dd','if='+str(volume),'of='+str(target),'bs=1M','oflag=seek_bytes',
        'seek='+str(start),'conv=notrunc','status=none'],check=True)
print('Single-process control ready',target)
