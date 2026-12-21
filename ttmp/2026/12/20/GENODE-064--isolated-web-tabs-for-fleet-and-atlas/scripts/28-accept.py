#!/usr/bin/env python3
"""Accept a freshly booted Fleet browser disk using real Reports and two loopback origins."""
import json, re, runpy, subprocess, sys, time
from pathlib import Path

s = Path(__file__).resolve().parent
l = s.parent/'sources/local'
name = sys.argv[1]
target = l/name
operator = runpy.run_path(str(s/'11-operator.py'))
fixture = l/'fixture.log'
port = fixture.read_text().splitlines()[0].split()[1]
origin = 'http://10.0.2.2:' + port
a,b='web_a','web_b'

def op(verb,**kw):
    return operator['send'](name,verb,**kw)

def inspect(tab):
    return op('inspect',id=tab)

def serial():
    return (l/(name+'.log')).read_text(errors='replace')

def q(*actions):
    subprocess.run(['bash',s/'03-guest.sh',name,*actions],check=True)

def wait(what,fn):
    # GENODE-063 operator deadline. Record failure rather than assuming a page is done.
    begin=time.monotonic()
    while time.monotonic()-begin<100:
        value=fn()
        if value:
            print('ok',what,round(time.monotonic()-begin,2),'s',flush=True)
            return value
        time.sleep(.5)
    raise RuntimeError('Timed out waiting for '+what)

def report(label):
    data=inspect(a)['report']
    (target/(label+'.report')).write_text(data)
    ids={row[0]:row[1:] for row in re.findall(r'\+ child (\w+) .*?version: (\d+) \| id: (\d+)',data)}
    print(label,ids,flush=True)
    return ids

def check(tab,verb,mode):
    before=fixture.stat().st_size
    data=inspect(tab)
    url=origin+'/'+mode
    fields=dict(id=tab,epoch=data['epoch'])
    if verb in ['start','restart','navigate']:fields['url']=url
    result=op(verb,**fields)
    def verify():
        new=fixture.read_text()[before:]
        match=re.search('/result/'+mode+r' (\{.+\})',new)
        if not match:return False
        flags=json.loads(match[1])
        print(tab,verb,mode,flags,flush=True)
        assert len(flags)==8 and all(flags.values()),flags
        assert 'cross-origin /allow' in new and 'cross-origin /deny' in new
        return True
    wait(tab+' '+verb+' '+mode,verify)
    def displayed():
        status=inspect(tab)
        assert status['epoch']==result['epoch']
        browser=status['browser']
        if browser.get('error'):raise RuntimeError(browser['error'])
        return (browser.get('address')==url and browser.get('frame') and browser.get('http')==200)
    wait(tab+' committed frame',displayed)

if __name__=='__main__':
    wait('shell',lambda:'Fleet ready packages=' in serial() and 'Tiles ready' in serial())
    q('sendkey f12','wait:1','sendkey meta_l-w')
    wait('Atlas',lambda:'Atlas ready' in serial())
    check(a,'start','seed')
    check(a,'navigate','read')
    check(b,'start','empty')
    q('wait:1','shot:profiles')
    pair=report('two-pairs')
    assert set(pair)=={'web_a_ui','web_a_render','web_b_ui','web_b_render'}
    check(b,'navigate','seed')
    check(a,'restart','empty')
    check(b,'reload','seed')
    # Change the URL on B to read back existing markers before retiring A.
    check(b,'navigate','read')
    current=report('after-restart')
    for role in ['_ui','_render']:
        assert current[b+role]==pair[b+role] and current[a+role]!=pair[a+role]
    op('stop',id=a,epoch=inspect(a)['epoch'])
    wait('A retired',lambda:'child web_a_' not in inspect(b)['report'])
    check(b,'reload','read')
    q('wait:1','shot:retired')
    op('install',package=operator['build_package'](operator['studio']/'apps/tasks',quiet=True))
    op('start',id='tasks')
    wait('Tasks',lambda:inspect('tasks')['state']=='ready')
    assert op('call',id='tasks',method='add',args='Read a browser report')['value']==1
    wait('Tasks mounted',lambda:'mounted fleet/tasks' in serial())
    q('wait:1','shot:tasks')
    op('stop',id=b,epoch=inspect(b)['epoch'])
    wait('both retired',lambda:'child web_' not in inspect('tasks')['report'])
    assert op('call',id='tasks',method='size',args=None)['value']==1
    report('tasks-only')
    op('stop',id='tasks')
    print('PASS guest isolation, storage, reload, independent recovery and Tasks')
