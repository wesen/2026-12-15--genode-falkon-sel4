#!/usr/bin/env python3
"""Extract approved navigation events and per-role peak counters, with no bodies or query strings."""
from pathlib import Path
import re,sys,json
root=Path(__file__).resolve().parents[1]/'sources'
for name in sys.argv[1:]:
    source=root/'local'/(name+'.log')
    peaks={}
    selected=[]
    for line in source.read_text(errors='replace').splitlines():
        line=re.sub(r'\x1b\[[0-9;]*m','',line).rstrip()
        match=re.search(r'fleet -> (web_[ab]_(?:render|ui))\] Web PD sampled peaks ram=(\d+) caps=(\d+) limits=(\d+)/(\d+)',line)
        if match:
            role,ram,caps,quota,avail=match.groups()
            prev=peaks.setdefault(role,dict(ram=0,caps=0))
            prev['caps']=max(prev['caps'],int(caps))
            if prev['ram']<int(ram):
                prev.update(ram=int(ram),ram_limit_at_peak=int(quota),cap_limit_at_ram_peak=int(avail))
        if re.search(r'\] (web_browser (started|content frame|navigation origin=)|Web (web_[ab] |split browser pid=|load stopped |resource destination=|first paint )|Content native endpoint |probe nav=\d+ (timing_ms|console |sample=\d+ event=stop)|DESK mounted fleet/|child "web_[ab]_(ui|render)" requests resources)',line):
            selected.append(line)
    report='\n'.join(selected)+'\n'+json.dumps(peaks,sort_keys=True,indent=2)+'\n'
    (root/(name+'-summary.txt')).write_text(report)
    print(name,len(selected),'selected events',peaks)
