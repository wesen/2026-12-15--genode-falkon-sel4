#!/usr/bin/env python3
"""Upgrade this first-run overlay to the private script layout without touching its source."""
import os
from pathlib import Path
import runpy
import subprocess
import shlex
import sys

module = runpy.run_path('repos/gems/experiments/split_browser/generate.py')
tree = module['TREE']
scratch = tree.parent / 'script-probe'
materialize = module['materialize']
materialize.__globals__['TREE'] = scratch
materialize()
for name in ('tools','third_party'):
    path = tree/name
    if path.is_symlink() and path.readlink() == module['SOURCE']/name:
        assert (scratch/name).is_dir() and not (scratch/name).is_symlink()
        path.rename(scratch/(name+'-old'))
        (scratch/name).rename(path)
materialize.__globals__['TREE'] = tree
materialize()
if len(sys.argv)>1:
    for line in Path(sys.argv[1]).read_text().splitlines():
        if ' ../tree/tools/typescript/ts_library.py ' in line:
            argv=shlex.split(line)
            assert argv[0]==str(Path('build/venv/bin/python3').absolute())
            subprocess.run(argv,cwd=module['OUT'],check=True)
            print('PASS',argv[1],argv[argv.index('--root_dir')+1])
