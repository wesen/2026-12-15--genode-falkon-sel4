#!/usr/bin/python3
"""Check this guide's relative references and syntax. No downloads or builds."""
import ast
from pathlib import Path
import re
import subprocess

ticket = Path(__file__).resolve().parents[1]
if not __debug__:
    raise SystemExit("Run without -O to execute the checks")

for source in sorted((ticket / "scripts").glob("*.py")):
    ast.parse(source.read_text(), filename=str(source))
    print("Parsed", source.name)
subprocess.run(["bash", "-n", ticket / "scripts/02-probe.sh"], check=True)

guide, = (ticket / "design-doc").glob("*.md")
text = guide.read_text()
assert text.count("\n```") % 2 == 0
sections = [int(x) for x in re.findall(r"^## (\d+)\.", text, re.M)]
assert sections == list(range(1, len(sections) + 1))
blocks = text.split("\n```")[1::2]
print(len(sections), "numbered sections,", len(blocks), "code blocks and diagrams,",
      "longest line in a block", max(len(l) for b in blocks for l in b.splitlines()))
for block in blocks:
    if block.startswith("sh\n"):
        subprocess.run(["bash", "-n"], input=block.partition("\n")[2], text=True, check=True)
print("Shell examples parsed")

links = 0
for page in [ticket / "index.md", ticket / "README.md", guide, *(ticket / "reference").glob("*.md")]:
    for target in re.findall(r"\]\(([^()]+)\)", page.read_text()):
        path = page.parent / target
        assert path.exists(), path
        links += 1
print(links, "relative links resolve")
