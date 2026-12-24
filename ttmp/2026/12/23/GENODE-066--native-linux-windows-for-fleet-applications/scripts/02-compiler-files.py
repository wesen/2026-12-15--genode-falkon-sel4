"""List the files of the compiler and its dependencies, to run the same tools on another machine.
usage: 02-compiler-files.py OUTPUT
"""
import os
import subprocess
import sys
want='libexpat1-dev libnss3-dev libnspr4-dev libdrm-dev libgbm-dev libgl-dev libx11-dev libxext-dev g++-13 gcc-13 g++ gcc cpp binutils libc6-dev python3 python3-venv python3.12 perl bison flex gperf ninja-build coreutils bash dash sed grep gawk findutils diffutils patch tar gzip bzip2 xz-utils file pkg-config util-linux make'.split()
st={}
for block in open('/var/lib/dpkg/status').read().split('\n\n'):
    d={}
    for l in block.split('\n'):
        if l[:1].strip() and ':' in l: k,v=l.split(':',1); d[k]=v.strip()
    if d.get('Status','').endswith(' installed') and d.get('Architecture') in('amd64','all'): st[d['Package']]=d
prov={}
for p,d in st.items():
    for x in d.get('Provides','').split(','):
        if x.strip(): prov.setdefault(x.split()[0],p)
seen,todo,missing=set(),list(want),[]
while todo:
    p=todo.pop()
    if p not in st: p=prov.get(p,p)
    if p in seen: continue
    if p not in st: missing.append(p); continue
    seen.add(p)
    for k in('Depends','Pre-Depends'):
        for alt in st[p].get(k,'').split(','):
            c=[a.split()[0].split(':')[0] for a in alt.split('|') if a.strip()]
            c=[x for x in c if x in st or x in prov]
            if c: todo.append(c[0])
files=set()
out=subprocess.run(['dpkg','-L',*[p if p in st and False else p+(':amd64' if st[p]['Architecture']=='amd64' else '') for p in seen]],capture_output=True,text=True)

for f in out.stdout.split('\n'):
    if f.startswith('/') and not f.startswith(('/usr/share/doc','/usr/share/man','/usr/share/locale','/usr/share/info')) and os.path.lexists(f):
        r=os.path.realpath(os.path.dirname(f))+'/'+os.path.basename(f)
        if not os.path.isdir(r) or os.path.islink(r): files.add(r)
open(sys.argv[1],'w').write('\n'.join(sorted(files))+'\n')
print(len(seen),'packages',len(files),'files',sum(os.lstat(f).st_size for f in files)//2**20,'MiB; missing',sorted(set(missing))[:10],out.stderr[:200])
