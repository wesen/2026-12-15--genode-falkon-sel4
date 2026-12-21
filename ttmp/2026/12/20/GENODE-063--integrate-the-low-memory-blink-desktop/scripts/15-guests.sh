#!/bin/bash
# Exercise the final, unpatched image using the built-in operator and QEMU monitor.
set -euo pipefail
s=$(dirname "$(realpath "$0")")
python3 -Bu "$s/06-trial.py" growth
python3 -Bu "$s/06-trial.py" repeat --quick
python3 -Bu "$s/07-evidence.py" reference growth repeat
python3 -Bu "$s/11-desktop.py" mixed
python3 -Bu "$s/14-mixed.py" oldmix mixed
