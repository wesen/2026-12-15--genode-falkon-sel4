#!/usr/bin/env python3
"""Keep the complete child accounting and selected display frames, omitting serial logs."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
from PIL import Image

root=Path(__file__).resolve().parents[1]
out=root/'sources'
sys.path.insert(0,str(next(root.parents[1].glob('17/GENODE-010--*'))/'scripts/10-serial'))
from fleet_db import children

for name in sys.argv[1:]:
    dest=out/'screenshots'
    dest.mkdir(exist_ok=True)
    run=out/'local'/name
    events=[]
    for line in (run/'boot.serial').read_text(errors='replace').splitlines():
        if re.search(r'DESK JS (Atlas|Tiles) ready|Notes ready total=|Studio ran the external source|native packs en-US ready',line):
            events.append(line)
    description={'markers':events,'samples':{}}
    for phase in ['first','tiles','atlas','restored']:
        report=(run/(phase+'.report')).read_text()
        rows=list(children(report))
        views=[x for x in rows if x[1]=='blink_window']
        workers=[x for x in rows if x[1]=='js_service']
        assert (len(views),len(workers))==((1,1) if phase=='first' else (6,7))
        data={'report':report}
        for which,group in [('views',views),('workers',workers)]:
            data[which]={x[0]:{'used_bytes':x[4],'used_caps':x[5]} for x in group}
            data[which+'_bytes']=sum(x[4] for x in group)
            data[which+'_caps']=sum(x[5] for x in group)
        pic=run/(phase+'.png')
        with Image.open(pic) as f:
            data['size']=f.size
            data['rgb_sha256']=hashlib.sha256(f.convert('RGB').tobytes()).hexdigest()
        if name=='mixed' and phase in ('tiles','atlas'):
            shutil.copyfile(pic,dest/(phase+'.png'))
        print(name,phase,*(round(data[k+'_bytes']/2**20,3) for k in ('views','workers')),data['views_caps'],data['workers_caps'])
        description['samples'][phase]=data
    (out/(name+'.json')).write_text(json.dumps(description,indent=2)+'\n')
