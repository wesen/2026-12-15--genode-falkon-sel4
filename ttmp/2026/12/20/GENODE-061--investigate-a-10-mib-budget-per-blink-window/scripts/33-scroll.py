#!/usr/bin/env python3
"""Quantify every RGB difference at 10 and 100 tasks. No similarity threshold."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy

from PIL import Image, ImageChops

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here / '16-ledger.py'))
out = api['out']


def frame(series, point):
    record = api['series'](series)['runs']['A1']
    evidence = record['fill'][point]
    path = out / 'startup' / 'screenshots' / f'{series}-{point[4:]}.png'
    if not path.exists():
        path = out / 'local' / series / 'A1' / f'probe61A1{point}.png'
    with Image.open(path) as image:
        rgb = image.convert('RGB')
    assert rgb.size == (1920,1080)
    assert sha256(rgb.tobytes()).hexdigest() == evidence['screen']
    assert sha256(rgb.crop((970,56,1910,1070)).tobytes()).hexdigest() == evidence['interior']
    assert record['fill']['generations'] == list(range(101))
    return rgb, record['inputs']


def compare(control, test, point):
    a, left = frame(control, point)
    b, right = frame(test, point)
    assert left == right
    difference = ImageChops.difference(a,b)
    bounds = difference.getbbox()
    n = 0
    if bounds:
        # Only the bounding box can contain changes. Count a pixel once
        # regardless of the number of unequal channels within that pixel.
        x0, y0, x1, y1 = bounds
        for y in range(y0,y1):
            for x in range(x0,x1):
                n += difference.getpixel((x,y)) != (0,0,0)
    largest = tuple(maximum for _,maximum in difference.getextrema())
    print(control, test, point, 'different pixels', n, 'of', a.width*a.height,
          'max absolute RGB', largest, 'bounds', bounds)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('control')
    parser.add_argument('test', nargs='+')
    args = parser.parse_args()
    for test in args.test:
        for point in ('rows10','rows100'):
            compare(args.control, test, point)
