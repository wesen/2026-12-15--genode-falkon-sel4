#!/usr/bin/env python3
"""Check the single source of the GENODE-061 report and prepare the vault copy."""
from pathlib import Path
from urllib.parse import quote
import argparse
import re
import shutil
import subprocess as sp
import yaml
from PIL import Image

ticket = Path(__file__).resolve().parents[1]
guide, = (ticket / 'design-doc').glob('04-*.md')
repo = Path(sp.check_output(['git','-C',ticket,'rev-parse','--show-toplevel'],text=True).strip())
slug = 'Reducing private memory in independent Blink windows on Genode'
article = f'ARTICLE - GENODE-061 - {slug}.md'
URL = 'https://github.com/wesen/2026-12-15--genode-falkon-sel4'
pattern = re.compile(r'(!?)\[([^\]\n]+)\]\(([^)\n]+)\)')
older = ['ARTICLE - GENODE-056 - What happens on the first access to a Blink data page',
         'ARTICLE - GENODE-059 - Reclaiming memory in a Blink desktop with allocator ownership']


def body():
    start, meta, source = guide.read_text().split('---\n',2)
    assert not start
    fields = yaml.safe_load(meta)
    assert fields['Title'] == slug and fields['Ticket'] == 'GENODE-061'
    assert fields['Summary'] and fields['WhatFor'] and fields['WhenToUse']
    assert source.count('\n# ') == 1 and source.count('```') % 2 == 0
    assert not re.search(r'\$[A-Z]+61|<!--|\bTODO\b',source)
    assert [int(n) for n in re.findall(r'^## (\d+)\.',source,re.M)] == list(range(1,14))
    return source.strip()+'\n'


def prepare(draft, commit=None):
    assets, paths = {}, set()
    def translate(m):
        image, desc, href = m.groups()
        if href.startswith('https://'):
            return m[0]
        path = (guide.parent / href).resolve(strict=True)
        assert path.is_file()
        rel = path.relative_to(repo).as_posix()
        paths.add(rel)
        if image:
            with Image.open(path) as f:
                f.verify()
            name = path.name if path.name.startswith('genode-061-') else 'genode-061-'+path.name
            assert assets.setdefault(name,path) == path
            return f'![{desc}](_assets/{name})'
        return f'[{desc}]({URL}/blob/{commit}/{quote(rel)})'
    text = pattern.sub(translate,draft)
    print(len(paths),'distinct local references,',len(assets),'verified images,',len(draft.split()),'words including tables and code')
    if commit:
        expected = sp.check_output(['git','-C',repo,'ls-tree','-r','--name-only',commit,'--',*sorted(paths)],text=True)
        assert set(expected.splitlines()) == paths, sorted(paths - set(expected.splitlines()))
        assert not sp.run(['git','-C',repo,'diff','--quiet',commit,'--',*sorted(paths)]).returncode
    return text, assets


def publish(vault, commit):
    source = body()
    assert sp.check_output(['git','-C',repo,'show',commit+':'+guide.relative_to(repo).as_posix()],text=True).endswith(source)
    text, assets = prepare(source,commit)
    day = vault/'Research/2026/12/20'
    assert day.is_dir()
    for topic in older:
        assert (day.parent/'19'/(topic+'.md')).is_file()
    directory = day/'_assets'
    directory.mkdir(exist_ok=True)
    for name,path in assets.items():
        target = directory/name
        if target.exists():
            assert target.read_bytes() == path.read_bytes(),target
        else:
            shutil.copyfile(path,target)
    folder = ticket.relative_to(repo).as_posix()
    summary = ('> [!summary] What the guest measured\n'
               '> The default edited Tasks window fell from 39.72 to 18.92 MiB with normal thread stacks. '
               'The largest single change was how the renderer delivered a 341,251-byte script to V8. '
               'Filling the list and changing it repeatedly showed why startup alone is an incomplete memory budget.\n')
    text = text.replace('# '+slug+'\n','# '+slug+'\n\n'+summary,1)
    text += '\n## Companion material\n\n'
    text += f'The [published experiment]({URL}/tree/{commit}/{folder}) contains the inputs, scripts, diary and captured evidence for this article. '
    text += 'The earlier experiments on page backing and allocator ownership are described in [['+older[0]+']] and [['+older[1]+']].\n'
    header = f"""---
title: "{slug}"
aliases: ["GENODE-061", "The private RAM cost of an independent Blink view"]
created: 2026-12-20
type: article
repo: /home/manuel/code/others/sculpt-lab/source
status: active
tags: [article, genode, sculpt, blink, memory, performance]
tickets: [GENODE-061, GENODE-062]
---
"""
    assert yaml.safe_load(header.split('---\n')[1])['title']==slug
    assert not re.search(r'\]\(\.\.?/', text)
    target = day/article
    result = header+'\n'+text
    if target.exists():
        assert target.read_text() == result, target
    else:
        target.write_text(result)
    for mark,desc,href in pattern.findall(result):
        if mark:
            assert (day/href).is_file()
    print(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault',type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('run with assertions enabled')
    if args.vault:
        head = sp.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip()
        publish(args.vault.resolve(),head)
    else:
        prepare(body())
