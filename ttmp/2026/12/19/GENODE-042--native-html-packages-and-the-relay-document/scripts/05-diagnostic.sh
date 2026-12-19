#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
python3 - "$here" <<'PY'
from pathlib import Path
import json,sys
here=Path(sys.argv[1])
day=here.parents[1]
compute=next(day.glob('GENODE-046--*/scripts'))
viewer=json.dumps((compute/'observatory.html').read_text()).replace('<','\\u003c')
test=(compute/'probe.js').read_text().replace('__OBSERVATORY_SOURCE__',viewer)
workbench=next(day.glob('GENODE-045--*/scripts/workbench.js')).read_text()
(here.parent/'sources/local/probe.js').write_text('window.__manual46=true;\n'+test+'\n'+workbench)
PY
