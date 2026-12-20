#!/usr/bin/env python3
"""Audit the installed vault copy against the ticket, published sources and measurements."""
from pathlib import Path
import json, re, sys, subprocess, yaml
ticket=Path(__file__).resolve().parents[1]
paper,= (ticket/'design-doc').glob('03-*.md')
art,pub=map(Path,sys.argv[1:])
def read(p):
    prefix,meta,body=p.read_text().split('---\n',2)
    assert not prefix
    return yaml.safe_load(meta),body.strip()
t,source=read(paper)
v,body=read(art)
assert v['title']==t['Title'] and body.startswith('# '+v['title']+'\n')
assert source==body.replace('(_assets/GENODE-059-','(../sources/screenshots/')
assert source.count('```')%2==0 and source.count('```mermaid')==3
assert not re.search(r'(?m) +$|<!--|TODO|§|\(@',body)
wiki=re.findall(r'\[\[([^\]]+)\]\]',body)
for name in wiki:assert (art.parent/(name+'.md')).exists(),name
labs=re.findall(r'https://github.com/wesen/sculpt-lab/(?:blob|tree)/([\da-f]+)/([^)]+)\)',body)
for ref,p in labs:
    subprocess.run(['git','-C',pub,'cat-file','-e',ref+':'+p],check=True)
imgs=re.findall(r'!\[[^\]]*\]\(([^)]+)\)',body)
assert len(set(imgs))==3
for f in imgs:
    data=(art.parent/f).read_bytes()
    assert data.startswith(b'\x89PNG') and data==(ticket/'sources/screenshots'/Path(f).name.removeprefix('GENODE-059-')).read_bytes()
d=json.loads((ticket/'sources/two-hosts.json').read_text())
r=d['runs']
for k,order in d['order'].items():
    for j,s in [(order[1],order[0]),(order[2],order[3])]:
        for z in ('full','repeat'):
            value=(r[j]['stages'][z]['pd']-r[s]['stages'][z]['pd'])/2**20
            assert f'{value:.2f}' in body
        for tag in (j,s):
            f=r[tag]['stages']['full']
            assert f"{f['pd']/2**20:.2f}" in body
            if k=='local':assert f"{f['used']/2**20:.2f}" in body
print(art.stat().st_size,'bytes,',len(body.split()),'words,',len(wiki),'notes,',len(labs),'source links,',len(imgs),'images, matched reports and validated pairwise figures')
