#!/bin/bash
# Exercise the same Linux host cross-check as GENODE-061 on an early,
# already-compiled ICU input, before offloading any more C++ work.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
proof=$(echo "$here"/../../GENODE-061--*/scripts)
sed -e 's@^work=.*@work=$PWD/build@' \
    -e 's@host/obj/v8/torque_generated_definitions/torque_generated_definitions_jumbo_1.o@host/obj/third_party/icu/bundled_icui18n/curramt.o@' \
    "$proof/22-host-stage.sh" > build/remote/host.sh
bash build/remote/host.sh "$1"
