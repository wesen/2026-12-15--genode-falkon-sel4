#!/bin/bash
# Build the JavaScript and HTML modules of the Fleet desktop from a Genode checkout.
# usage: 01-modules.sh CHECKOUT OUTPUT [SHELL]   SHELL is . for Atlas, tiles, or both
# Same composition as workspace/studio/fleet/stage.py, without the depot.
set -euo pipefail
x=$(realpath "$1")/repos/gems/experiments
out=$(realpath -m "$2")
shell=${3:-.}
mkdir -p "$out"
(cd "$x/workspace" && node studio/build.mjs && node studio/build.mjs studio/relay/dashboard "$out/dashboard.json") >/dev/null
document=$x/desktop_shell/ui/$shell/dist/index.html
if [[ $shell == both ]]; then
    for s in . tiles; do (cd "$x/desktop_shell/ui/$s" && node "$x/workspace/build.mjs" Fleet) >/dev/null; done
    (cd "$x/desktop_shell/ui" && node switch/build.mjs) >/dev/null
    document=$x/desktop_shell/ui/dist/desktop.html
else
    (cd "$x/desktop_shell/ui/$shell" && node "$x/workspace/build.mjs" Fleet) >/dev/null
fi
cp "$x/workspace/dist/studio/index.html" "$out/studio.html"
cp "$document" "$out/shell.html"
node - "$x" "$out" <<'JS'
const {readFileSync:read,writeFileSync:write}=require('fs'),[x,out]=process.argv.slice(2)
const studio=x+'/workspace/studio/',runtime=read(x+'/services/js/runtime.js','utf8')
const program=(...names)=>{
  let code=names.map(n=>read(studio+n+'.js','utf8')).join('\n')
  if(names.includes('fleet/manager'))code+='\nconst dashboardTemplate='+read(out+'/dashboard.json','utf8')+'\n'
  const script=runtime.replace('/* application */',()=>code)
  new Function(script)
  return script
}
write(out+'/worker.js',program('fleet/worker'))
write(out+'/manager.js',program('fleet/policy','fleet/manager','relay/system-manager','relay/compute-manager'))
JS
(cd "$out" && sha256sum studio.html shell.html worker.js manager.js)
