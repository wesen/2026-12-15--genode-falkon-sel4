#!/bin/bash
# Run from the prepared source root after tool/stage-fleet.
set -euo pipefail
fl=repos/gems/experiments/workspace/studio/fleet
raw=depot/lab/raw/fleet/local
dist=repos/gems/experiments/workspace/dist/studio
cmp depot/lab/raw/js_svc_http/local/index.html "$dist/index.html"
node - "$fl" <<'JS'
const {readFileSync}=require('node:fs')
const assert=require('node:assert/strict')
const graph=new Function(readFileSync(process.argv[2]+'/policy.js','utf8')+'\nreturn graph')()
const pkg={id:'tasks',network:false,database:'private',window:true,resources:{ram:64,caps:1024}}
const cfg=graph([{pkg,epoch:1}])
const [,worker,ui]=cfg.split('+ start ')
assert.match(worker,/^tasks /)
assert.match(worker,/libc\.lib\.so \| \+ parent \| label: worker_libc\.lib\.so/)
assert.doesNotMatch(worker,/ui_libc/)
assert.match(ui,/^tasks_ui /)
assert.match(ui,/libc\.lib\.so \| \+ parent \| label: ui_libc\.lib\.so/)
assert.doesNotMatch(ui,/worker_libc/)
console.log('Distinct libc routes for worker and view')
JS
if grep -qx desktop build/blink/out/window.profile;then
    cmp "$dist/studio.html" "$raw/index.html"
    cmp "$dist/studio.js" "$raw/studio.js"
    grep -Fx "config | raster_rows: 66 | script_bytes: $(stat -c%s "$raw/studio.js")" "$raw/notes.config"
    if cmp -s "$raw/worker_libc.lib.so" "$raw/ui_libc.lib.so";then exit 1;fi
else
    cmp "$dist/index.html" "$raw/index.html"
    cmp "$raw/worker_libc.lib.so" "$raw/ui_libc.lib.so"
    test ! -e "$raw/studio.js"
    grep -qx config "$raw/notes.config"
fi
for role in relay desktop_notes relay_preview;do
    if [[ $# == 1 ]];then
        test -s "$raw/$role.html"
        test "$(cat "$raw/$role.role")" = "$role"
    else
        test ! -e "$raw/$role.html"
        test ! -e "$raw/$role.role"
    fi
done
sha256sum "$raw"/{*libc.lib.so,index.html} depot/lab/raw/desktop_shell/local/index.html
