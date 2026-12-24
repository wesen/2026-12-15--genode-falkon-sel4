#!/bin/bash
# Link the programs that contain V8 or Blink where the object files are, and fetch them.
# usage: 03-link.sh HOST [blink_app] [fleet_worker]    (run from the checkout)
set -euo pipefail
host=$1; shift
code=repos/gems/experiments far=genode-066/root$PWD desk=build/blink/linux/desktop
rsync -a --delete $code/blink/linux $code/blink/renderer $code/blink/src "$host:$far/$code/blink/"
ssh "$host" mkdir -p "$far/$code/services"
rsync -a --delete $code/services/linux $code/services/include "$host:$far/$code/services/"
for program in "${@:-fleet_worker}"; do
    [[ $program = blink_app ]] && dir=blink || dir=services
    ssh "$host" bwrap --bind genode-066/root / --dev /dev --proc /proc --tmpfs /tmp --unshare-all --die-with-parent \
        --clearenv --setenv PATH /usr/bin --chdir "$PWD/$code/$dir/linux" make "../../../../../$desk/$program"
    rsync -z "$host:$far/$desk/$program" $desk/
done
ls -la $desk | awk '{print $5, $9}' | grep -E "blink_app|fleet_worker"
