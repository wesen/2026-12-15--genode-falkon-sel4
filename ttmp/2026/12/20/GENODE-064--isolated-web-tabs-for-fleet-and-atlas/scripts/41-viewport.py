#!/usr/bin/env python3
"""Run after 28-accept.py with the shell in Atlas mode. No pointer movements required."""
from pathlib import Path
import runpy,sys,re

h=runpy.run_path(str(Path(__file__).with_name('28-accept.py')))
op,inspect,q,check,wait,report,serial,fixture,a,b=(h[k] for k in
   ('op','inspect','q','check','wait','report','serial','fixture','a','b'))
initial=len(serial())
def switch(to):
    since=len(serial())
    q('sendkey meta_l-w')
    wait('shell '+to,lambda:to+' ready' in serial()[since:])

def readback(tab,mode,lo,hi,start):
    # Observe the three ends independently, including odd dimensions. The initial
    # 960x640 viewport is not evidence of a layout request.
    def match():
        log=serial()[initial:]
        ids=re.findall('DESK mounted fleet/'+tab+r' id=(\d+)',log)
        if not ids:return
        sizes=re.findall('DESK request id='+ids[-1]+r' size=(\d+)x(\d+)',log)
        if not sizes:return
        w,height=map(int,sizes[-1])
        if not lo<=w<hi:return
        if not re.search(tab+r'_ui\] web_browser content frame '+str(w)+'x'+str(height)+r' generation=',log):return
        cols=1 if w<756 else 2
        target=f'/viewport/{mode}/{w}/{height}/{cols}'
        if target not in fixture.read_text()[start:]:return
        return w,height,cols
    dims=wait(tab+' request, frame and JS layout',match)
    print('MATCH',tab,*dims,flush=True)
    return dims

def snap(name):
    assert inspect(a)['browser']['address']==h['origin']+'/seed'
    q('wait:1','shot:'+name)

if __name__=='__main__':
    switch('Tiles')
    before=whole=len(fixture.read_text())
    check(a,'start','seed')
    # Sketch starts in column one. With two equal columns the page is wider
    # than two cards and narrower than the 960px Atlas opening width.
    wide=readback(a,'seed',756,960,before)
    snap('wide')
    before=len(fixture.read_text())
    check(b,'start','empty')
    narrow=readback(a,'seed',1,756,before)
    readback(b,'empty',1,756,before)
    snap('narrow')
    pairs=report('tile-pairs')
    before=len(fixture.read_text())
    op('stop',id=b,epoch=inspect(b)['epoch'])
    assert readback(a,'seed',756,960,before)==wide
    before=len(fixture.read_text())
    q('sendkey meta_l-f')
    readback(a,'seed',961,1921,before)
    snap('expanded')
    before=len(fixture.read_text())
    switch('Atlas')
    assert readback(a,'seed',960,961,before)==(960,640,2)
    snap('restored')
    lone=report('tile-restored')
    assert all(lone[a+role]==pairs[a+role] for role in ('_ui','_render'))
    assert fixture.read_text()[whole:].count('page /seed')==1
    print('PASS shell, Viz and JS agree across tile changes and Atlas restore')
