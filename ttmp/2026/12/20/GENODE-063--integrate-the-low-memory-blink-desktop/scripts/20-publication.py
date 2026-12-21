#!/usr/bin/env python3
"""Check the single source of the GENODE-063 report and prepare the vault copy."""
from pathlib import Path
from urllib.parse import quote
import argparse
import re
import shutil
import subprocess as sp
import yaml
from PIL import Image

ticket = Path(__file__).resolve().parents[1]
guide, = (ticket / 'design-doc').glob('01-*.md')
repo = Path(sp.check_output(['git','-C',ticket,'rev-parse','--show-toplevel'],text=True).strip())
slug = 'Building a low-memory Blink desktop on Genode'
article = f'ARTICLE - GENODE-063 - {slug}.md'
URL = 'https://github.com/wesen/2026-12-15--genode-falkon-sel4'
pattern = re.compile(r'(!?)\[([^\]\n]+)\]\(([^)\n]+)\)')
older = 'ARTICLE - GENODE-061 - Reducing private memory in independent Blink windows on Genode'
fork = 'https://github.com/wesen/genode-sculpt/'
revision = 'b80d4f714307998aebbdd238601c6752e5afc268'


def check_source(draft):
    paths = set()
    for _, _, href in pattern.findall(draft):
        if href.startswith(fork):
            kind, pin, path = href[len(fork):].split('/', 2)
            assert pin == revision
            found = sp.check_output(['git', 'cat-file', '-t', pin + ':' + path], text=True).strip()
            assert kind == found, path
            paths.add(path)
    assert paths
    print(len(paths), 'source references checked against Genode', revision)


def body():
    start, meta, source = guide.read_text().split('---\n',2)
    assert not start
    fields = yaml.safe_load(meta)
    assert fields['Title'] == slug and fields['Ticket'] == 'GENODE-063'
    assert fields['Summary'] and fields['WhatFor'] and fields['WhenToUse']
    assert source.count('\n# ') == 1 and source.count('```') % 2 == 0
    assert not re.search(r'\$[A-Z]+61|<!--|\bTODO\b',source)
    assert [int(n) for n in re.findall(r'^## (\d+)\.',source,re.M)] == list(range(1,13))
    assert "FORK" not in source
    check_source(source)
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
            name = path.name if path.name.startswith('genode-063-') else 'genode-063-'+path.name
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
    assert (day/(older+'.md')).is_file()
    directory = day/'_assets'
    directory.mkdir(exist_ok=True)
    for name,path in assets.items():
        target = directory/name
        if target.exists():
            assert target.read_bytes() == path.read_bytes(),target
        else:
            shutil.copyfile(path,target)
    folder = ticket.relative_to(repo).as_posix()
    text += '\n## Companion material\n\n'
    text += f'The [investigation]({URL}/tree/{commit}/{folder}) contains the build scripts, diary and guest reports. '
    text += 'The original measurements and individual experiments are in [['+older+']].\n'
    header = f"""---
title: "{slug}"
aliases: ["GENODE-063", "Fleet desktop build and memory verification"]
created: 2026-12-20
type: article
repo: /home/manuel/code/others/sculpt-lab/source
status: active
tags: [article, genode, sculpt, blink, v8, memory, performance]
tickets: [GENODE-063]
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
    parser.add_argument('--commit', help='Research commit with the report and all exhibits')
    args = parser.parse_args()
    if not __debug__:
        parser.error('run with assertions enabled')
    if args.vault:
        head = sp.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip()
        publish(args.vault.resolve(),args.commit or head)
    else:
        prepare(body())
