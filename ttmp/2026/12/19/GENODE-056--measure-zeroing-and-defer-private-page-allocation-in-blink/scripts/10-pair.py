#!/usr/bin/env python3
"""Project matched lifetimes into two Tap tables, with the controls kept separate."""
from pathlib import Path
import json,re,runpy
here=Path(__file__).resolve().parent
out=here.parent/'sources'
check=runpy.run_path(str(here/'08-verify.py'))['check']
e,p=map(check,('eager56','paged56'))
rows=[]
def send(kind,**fields):
    rows.append(json.dumps(dict(run='tables56',type='paging.'+kind,data=fields),separators=(',',':')))

for stage in ('first','full','held','repeat'):
    assert e[stage].keys()==p[stage].keys()
    keys=e['full'] if stage=='first' else e[stage]
    for key in keys:
        a,b=e[stage][key],p[stage][key]
        send('match',stage=stage,child=a['child'].removesuffix('_ui'),epoch=a['epoch'],
             eager=a['pd'],paged=b['pd'],saved=a['pd']-b['pd'],touched=b['table_bytes'],
             eagerLive=a['live'],pagedLive=b['live'],eagerRW=a['rw'],pagedRW=b['rw'],
             eagerMs=a['clear_ms'],pagedMs=b['clear_ms'],eagerInit=a['frame_ms'],pagedInit=b['frame_ms'])
for run in ['probe56','quiet56']:
    lines=(out/(run+'-controls.txt')).read_text().splitlines()
    khz=int(lines[0].split('=')[1])
    for kind in ['eager','lazy']:
        d={k:int(v) for s in lines if s.startswith('TEST56 '+kind+' ')
           for k,v in re.findall(r'(\w+)=(\d+)',s)}
        send('cost',core=run,mode=kind,**{k:round(d[k+'_ticks']/khz,6) for k in ['setup','edge','fill','repeat']})
(out/'pairs.ndjson').write_text('\n'.join(rows)+'\n')
