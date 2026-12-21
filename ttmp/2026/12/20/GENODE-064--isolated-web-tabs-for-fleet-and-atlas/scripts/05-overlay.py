#!/usr/bin/env python3
"""Regenerate only the three private split-browser overrides from a scratch copy."""
import difflib
import subprocess
from pathlib import Path

root = Path("repos/gems/experiments")
for old, new in [("gn/browser.cc","browser.cc"),("gn/browser_api.h","browser_api.h"),
                 ("src/app/web_browser/main.cc","window.cc")]:
    before = (root/"web_browser"/old).read_text()
    after = (Path("build/controls")/new).read_text()
    patch = root/"split_browser/patches"/(old+".patch")
    diff = difflib.unified_diff(before.splitlines(True),after.splitlines(True),
                                "a/"+old,"b/"+old,n=0)
    patch.write_text("".join(diff))
    assert subprocess.check_output(["patch","--batch","--fuzz=0","-s","-o","-",
           root/"web_browser"/old,patch], text=True) == after
    print("Replay OK",old)
