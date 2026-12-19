#!/bin/bash
set -e
export PATH=/home/manuel/.local/bin:/usr/local/bin:/usr/bin:/bin
cd "/home/manuel/code/wesen/2026-12-15--genode-falkon-sel4"
source=/home/manuel/code/others/sculpt-lab/source
tk=$(echo ttmp/2026/12/18/GENODE-036--*);docmgr doc relate --doc "$tk"/design-doc/01-* --file-note "$source/repos/gems/experiments/desktop_shell/ui/main.tsx:Primary implementation" --file-note "$source/repos/gems/experiments/workspace/studio/fleet/policy.js:Capacity and package validation"
docmgr task check --ticket GENODE-036 --id 01lh
docmgr doctor --ticket GENODE-036 --stale-after 30
tk=$(echo ttmp/2026/12/18/GENODE-037--*);docmgr doc relate --doc "$tk"/design-doc/01-* --file-note "$source/repos/gems/experiments/workspace/studio/fleet/manager.js:Primary implementation" --file-note "$source/repos/gems/experiments/workspace/studio/fleet/policy.js:Capacity and package validation"
docmgr task check --ticket GENODE-037 --id vnkd
docmgr doctor --ticket GENODE-037 --stale-after 30
tk=$(echo ttmp/2026/12/18/GENODE-038--*);docmgr doc relate --doc "$tk"/design-doc/01-* --file-note "$source/repos/gems/experiments/workspace/studio/apps/console/view.tsx:Primary implementation" --file-note "$source/repos/gems/experiments/workspace/studio/fleet/policy.js:Capacity and package validation"
docmgr task check --ticket GENODE-038 --id ad3c
docmgr doctor --ticket GENODE-038 --stale-after 30
