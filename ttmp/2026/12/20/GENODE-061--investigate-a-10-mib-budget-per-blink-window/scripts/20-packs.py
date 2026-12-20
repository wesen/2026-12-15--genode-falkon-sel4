#!/usr/bin/env python3
"""Check the generated pack configuration and locale label before the guest trial.
From the prepared Genode source checkout with the private Chromium build in b61-stage.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import runpy
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
harness = runpy.run_path(str(here / '02-run.py'))
build = Path.cwd().parent / 'b61-stage/build/blink'
public = build / 'out/gen/third_party/blink/public'
sys.path.insert(0, str(build / 'tree/tools/grit'))
from grit.format.data_pack import ReadDataPackFromString

with TemporaryDirectory(dir=here.parent / 'sources/local') as work:
    folder = Path(work)
    for name, group in [('blink_resources.pak', 'resources'), ('blink_strings_en-US.pak', 'strings')]:
        path = public / group / name
        (folder / name).symlink_to(path)
        print(name, path.stat().st_size, harness['digest'](path.read_bytes()))
    headers = public / 'strings/grit/blink_strings.h'
    reset = int(re.search(r'^#define IDS_FORM_RESET_LABEL (\d+)', headers.read_text(), re.M)[1])
    table = ReadDataPackFromString((folder / 'blink_strings_en-US.pak').read_bytes())
    assert table.resources[reset] == b'Reset'
    print('English locale fixture', reset, table.resources[reset].decode())
    for name in ('raw/fleet/local/notes.config', 'raw/desktop_shell/local/desktop_shell.config'):
        original = harness['deployed_text'](name)
        for negative in ([False, True] if name.endswith('/notes.config') else [False]):
            config = harness['native_packs'](original, folder, negative)
            assert '.pak' not in config
            path = folder / 'probe.config'
            path.write_text(config)
            sp.run(['tool/hid', 'check', path], check=True)
            print(name, 'invalid length test' if negative else 'normal', config.splitlines()[0])
