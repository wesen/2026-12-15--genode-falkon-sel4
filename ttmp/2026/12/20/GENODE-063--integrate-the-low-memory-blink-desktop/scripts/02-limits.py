"""Limit concurrent Linux host compiles as well as local preprocessing."""
from pathlib import Path
path = Path('host/toolchain.ninja')
tools = path.read_text()
for rule in ('host_cc', 'host_cxx'):
    token = 'rule ' + rule + '\n'
    assert tools.count(token) == 1
    tools = tools.replace(token, token + '  pool = host_cpu\n')
Path('uu/host.ninja').write_text('pool host_cpu\n  depth = 5\n' + tools)
graph = Path('uu.ninja')
text = graph.read_text()
assert text.count('subninja host/toolchain.ninja') == 1
graph.write_text(text.replace('subninja host/toolchain.ninja', 'subninja uu/host.ninja'))
