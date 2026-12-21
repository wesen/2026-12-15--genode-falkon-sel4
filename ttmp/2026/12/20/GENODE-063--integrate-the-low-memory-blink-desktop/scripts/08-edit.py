#!/usr/bin/env python3
"""Stage an isolated copy of the edited Studio bundle and check the exact byte extent."""
from pathlib import Path
import hashlib
import shutil
import subprocess as sp
import tempfile

repo = Path.cwd()
ws = repo / 'repos/gems/experiments/workspace'
docs = repo / 'build/fleet-documents'
fleet = repo / 'depot/lab/raw/fleet/local'
files = sorted(x for x in fleet.iterdir() if x.is_file())
def manifest():
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}

def stage(source):
    sp.run(['python3','-B',source / 'studio/fleet/stage.py',docs],check=True)

with tempfile.TemporaryDirectory(dir=repo / 'build') as tmp:
    path = Path(tmp) / 'workspace'
    shutil.copytree(ws, path, ignore=shutil.ignore_patterns('node_modules','dist','__pycache__'))
    (path / 'node_modules').symlink_to(ws / 'node_modules')
    (path.parent / 'services').symlink_to(ws.parent / 'services')
    client = path / 'studio/client.tsx'
    client.write_text(client.read_text()+'\ngenode.log("edited UI bundle")\n')
    sp.run(['node','studio/build.mjs'],cwd=path,check=True)
    before = manifest()
    length = (fleet / 'studio.js').stat().st_size
    print('original', length)
    try:
        stage(path)
        data = (fleet / 'studio.js').read_bytes()
        assert b'edited UI bundle' in data and len(data)!=length
        assert data == (path / 'dist/studio/studio.js').read_bytes()
        assert (fleet / 'notes.config').read_text().splitlines()[0].endswith('script_bytes: '+str(len(data)))
        changed = {k for k,v in manifest().items() if before[k]!=v}
        assert changed == {'studio.js','notes.config'},changed
        print('edited',len(data),'changed',sorted(changed))
        script = path / 'dist/studio/studio.js'
        script.write_bytes(data + b'\0')
        invalid = sp.run(['python3','-B',path / 'studio/fleet/stage.py',docs],capture_output=True)
        assert invalid.returncode and b'invalid one-byte Studio bundle' in invalid.stderr
        print('zero-padded source rejected')
    finally:
        stage(ws)
    assert manifest()==before
    print('all Fleet files restored')
