#!/usr/bin/env python3
"""Issue a single Fleet command over the disposable guest's serial port."""
import argparse
from pathlib import Path
import json
import sys

studio = Path('repos/gems/experiments/workspace/studio').resolve()
sys.path.insert(0,str(studio))
from deploy import exchange,build_package

def send(name,op,**data):
    value,_ = exchange('../'+name+'.operator',dict(op=op,**data))
    if isinstance(value,dict) and 'error' in value:
        raise RuntimeError(value['error'])
    return value

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name')
    p.add_argument('op')
    p.add_argument('id',nargs='?')
    p.add_argument('url',nargs='?')
    args=p.parse_args()
    data={}
    if args.op=='install':
        data['package']=build_package(studio/'apps'/args.id,quiet=True)
    elif args.id:
        data['id']=args.id
    if args.url:
        data['url']=args.url
    if args.op in ['navigate','back','forward','reload']:
        data['epoch']=send(args.name,'inspect',id=args.id)['epoch']
    result=send(args.name,args.op,**data)
    if args.op=='inspect':
        report=result.pop('report')
        print('\n'.join(line for line in report.splitlines() if '+ child ' in line))
    print(json.dumps(result,indent=1))
