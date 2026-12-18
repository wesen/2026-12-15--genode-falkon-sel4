#!/bin/bash
# A local layout test. It has no network resources or guest dependency.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
profile=$(mktemp -d)
trap 'rm -rf -- "$profile"' EXIT
google-chrome --headless --disable-gpu --disable-background-networking \
  --user-data-dir="$profile" --window-size=900,640 --force-device-scale-factor=1 \
  --dump-dom "file://$here/01-rectangles.html" > "$profile/page"
python3 - "$profile/page" <<'PY'
from pathlib import Path
import sys
out = Path(sys.argv[1]).read_text().split('<pre id="result">',1)[1].split('</pre>',1)[0]
if not out.startswith('state,') or not out.endswith('0'):
    raise SystemExit('incomplete host probe')
print(out)
PY
