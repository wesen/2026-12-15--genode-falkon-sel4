#!/usr/bin/env python3
"""Public pages via the same Fleet command path as the address bar. Times is log-only."""
from pathlib import Path
from urllib.parse import urlsplit
import runpy,sys,time,json

h=runpy.run_path(str(Path(__file__).with_name('28-accept.py')))
op,inspect,q,wait,serial,a=(h[k] for k in ('op','inspect','q','wait','serial','a'))
urls={
    'genode':'https://genode.org/',
    'amazon':'https://www.amazon.com/',
    'search':'https://www.amazon.com/s?k=notebook',
    'youtube':'https://www.youtube.com/',
    'results':'https://www.youtube.com/results?search_query=genode',
    'times':'https://www.nytimes.com/',
}
def visit(label):
    url=urls[label]
    site=urlsplit(url)
    before=inspect(a)
    begin=len(serial())
    op('navigate' if before['epoch'] else 'start',id=a,epoch=before['epoch'],url=url)
    start=time.monotonic()
    def committed():
        page=inspect(a)['browser']
        if page.get('error'):raise RuntimeError(page['error'])
        if not page.get('frame') or not page.get('http'):return
        if 'web_browser navigation origin='+site.scheme+'://'+site.hostname not in serial()[begin:]:return
        if urlsplit(page.get('address','')).hostname!=site.hostname:return
        if page['http']==202:return
        return page
    page=wait(label+' navigation and frame',committed)
    def status(phase,p):
        print(label,phase,'seconds',round(time.monotonic()-start,2),
              {k:p[k] for k in ('http','frame','loading','back','forward')},flush=True)
    status('committed',page)
    # Keep the observation interval used by the mixed-browsing control.
    delay=45 if label in ('youtube','results') else 28
    time.sleep(delay)
    page=inspect(a)['browser']
    status('observed',page)
    current=urlsplit(page.get('address',''))
    if label!='times' and current.hostname==site.hostname and page['frame']:
        q('shot:live-'+label)
    for line in serial()[begin:].splitlines():
        if 'web_a_ui]' in line and any(word in line for word in
                ('Web split browser pid=', 'Web first paint ', 'Web load stopped ', 'web_browser content frame ')):
            print(line,flush=True)
if __name__=='__main__':
    for label in sys.argv[2:]:visit(label)
