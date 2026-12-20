#!/bin/bash
# Wheel, double click and the sizes of Atlas, in frames. After 11-input.sh in the same
# guest: Files shows input.txt below two title bars in the second column.
# usage, from the Genode checkout: 12-scroll.sh RUN
G=$1
here=$(dirname "$(realpath "$0")")
source "$here/04-guest.sh"
mouse() { python3 -B "$here/05-mouse.py" "$G" "$@" >/dev/null; }
frame() { shot "$1" >/dev/null; }
mouse 800,700
a=('sendkey ctrl-a' wait:0.3)
for i in 1 2 3 4 5; do a+=("text:line $i" 'sendkey ret' wait:0.1); done
a+=('sendkey ctrl-a' wait:0.3 'sendkey ctrl-c' wait:0.4 'sendkey ctrl-end' wait:0.3)
for i in $(seq 18); do a+=('sendkey ctrl-v' wait:0.15); done
hmp "${a[@]}" wait:0.8 >/dev/null; frame w1
mouse wheel:900,600,-8; frame w2
mouse wheel:900,600,3; frame w6
mouse double:655,400; frame w3
hmp 'sendkey meta_l-w' wait:2 >/dev/null; frame w4
log=$(realpath "$here/../sources/local")/$G.serial
mouse drag:941,971,-200,-150; hmp wait:1 >/dev/null; frame w5
echo "after dragging the corner: $(grep -a 'blink resized' "$log" | tail -1 | sed 's/.*-> //')"
hmp 'sendkey meta_l' wait:1 >/dev/null
echo "Super alone: $(grep -a 'DESK frame' "$log" | tail -1 | sed 's/.*\(focus=\)/\1/') (0 while the menu is open)"
hmp 'sendkey esc' wait:0.5 'sendkey meta_l-w' wait:1.5 >/dev/null
echo "back in Tiles: $(grep -a 'blink resized' "$log" | tail -4 | sed 's/.*-> //' | tr '\n' ',')"
grep -a 'DESK refused' "$log" | tail -2
op call files read '"input.txt"' | cut -c1-120
python3 - "$(realpath "$here/../sources/local/frames")/$G" <<'P'
import sys
from PIL import Image
c = Image.new('RGB', (1930, 1640))
for i in range(6):
    c.paste(Image.open(f'{sys.argv[1]}-w{i+1}.png').resize((960, 540), Image.LANCZOS), ((i%2)*970, (i//2)*550))
c.save(sys.argv[1]+'-w.png')
P
