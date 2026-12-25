#!/usr/bin/env python3
"""Check that the files exist which a document links to or names with a full path.
usage: 10-check-links.py FILE..."""
import pathlib
import re
import sys
bad = 0
for name in sys.argv[1:]:
    f = pathlib.Path(name); text = f.read_text()
    places = [(m, f.parent / m.split('#')[0]) for m in re.findall(r'\]\(([^)\s]+)\)', text) if '://' not in m and not m.startswith('#')]
    places += [(m, pathlib.Path(m)) for m in re.findall(r'`(/home/[^`]+)`', text)]
    vault = pathlib.Path('/home/manuel/code/wesen/go-go-golems/go-go-parc')
    places += [(m, vault / m) for m in re.findall(r'`((?:Projects|Research)/[^`]+)`', text)]
    code = pathlib.Path('/home/manuel/code/others/sculpt-lab/g66/repos/gems/experiments')
    places += [(m, code / m) for m in re.findall(r'`((?:blink|services|host|workspace|desktop_shell|native_html)/[^`\s]+)`', text)]
    for shown, place in places:
        if not pathlib.Path(str(place).replace('%20', ' ')).exists(): print(f'{name}: missing: {shown}'); bad += 1
    print(f'{name}: {len(places)} places checked')
sys.exit(bool(bad))
