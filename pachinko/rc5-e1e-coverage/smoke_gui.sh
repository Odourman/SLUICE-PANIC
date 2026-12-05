#!/bin/bash
set -euo pipefail
export PATH=/mnt/data/coverage_lab/toolchain/kit/bin:$PATH LD_LIBRARY_PATH=/mnt/data/coverage_lab/toolchain/kit/lib SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy
cd /mnt/data/coverage_lab/new/toolchain_smoke_alt
mkdir -p home; export HOME=$PWD/home
stella -fullscreen 0 -vsync 0 -video software -autopause 0 -bs 4K -format NTSC -audio.enabled 0 ../toolchain_smoke/first.bin >stella.log 2>&1 &
p=$!; trap 'kill $p 2>/dev/null || true; wait $p 2>/dev/null || true' EXIT
w=''; for i in $(seq 1 100); do kill -0 "$p"; w=$(xdotool search --onlyvisible --pid "$p" 2>/dev/null | tail -1 || true); test -z "$w" || break; sleep .15; done
test -n "$w"; xdotool windowfocus "$w"
sleep 1; scrot -z -o before.png
xdotool keydown space; sleep 1; scrot -z -o pressed.png
xdotool keyup space; sleep 1; scrot -z -o released.png
python - <<'PY'
from PIL import Image
from collections import Counter
def large(p):
 c=Counter(Image.open(p).convert('RGB').getdata());return {k for k,v in c.items() if v>sum(c.values())*.10}
a,b,c=map(large,['before.png','pressed.png','released.png']);print('dominant RGB',a,b,c);assert a-b and b-a and a&b;assert a==c
PY
echo GUI_SMOKE_PASS
