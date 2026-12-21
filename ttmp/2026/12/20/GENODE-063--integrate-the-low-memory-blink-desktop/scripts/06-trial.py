#!/usr/bin/env python3
"""Exercise an unmodified Fleet disk with GENODE-061's Tasks workload."""
from argparse import ArgumentParser, Namespace
from pathlib import Path
import runpy
import sys
import tempfile

ticket = Path(__file__).resolve().parents[1]
local = ticket / 'sources/local'
proof = next(ticket.parent.glob('GENODE-061--*')) / 'scripts'
sys.path.insert(0, str(proof))
runner = runpy.run_path(str(proof / '02-run.py'))
cli = ArgumentParser(description=__doc__)
cli.add_argument('name', help='a fresh run directory, e.g. growth')
cli.add_argument('--image', type=Path, default=local / 'desktop.img')
cli.add_argument('--quick', action='store_true', help='before, after, zoom, restore')
cli.add_argument('--play', choices=('gtk', 'sdl', 'none'))
args = cli.parse_args()
# Supply a complete image to the same trial that generated the comparison
# screenshots. Skip prepare_series: it would patch the disk under test.
trial = runner['trial']
opts = Namespace(play=args.play, series=args.name, packs=True, bad_pack_size=False,
                 native_control=None, fill=not args.quick, cycle=not args.quick)
pkg = runner['build_package'](runner['studio'] / 'apps/tasks', quiet=True)
with tempfile.TemporaryDirectory(dir=local) as tmp:
    run = Path(tmp) if args.play else local / args.name
    if not args.play:
        run.mkdir()
    trial.__globals__.update(args=opts, local=run, base=args.image.resolve(strict=True))
    trial('A1', pkg, True)
