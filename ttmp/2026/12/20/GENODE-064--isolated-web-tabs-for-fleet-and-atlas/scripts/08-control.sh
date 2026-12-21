#!/bin/bash
# Once the GENODE-010 control on split-04.img shows the initial site.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
q(){ bash "$s/03-guest.sh" control64 "$@"; }
q 'sendkey f12' wait:1 shot:before
# Early and late samples only. Navigation must be confirmed against the log.
for site in amazon youtube;do
    q url "https://www.$site.com/"
    sleep 24; q "shot:$site"
    sleep 35; q "shot:$site-late"
done
# Times checks use the navigation log only.
q url https://www.nytimes.com/
sleep 90
q quit
