#!/usr/bin/env bash
set -euo pipefail
export SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy
kit="${ATARI_KIT:?Set ATARI_KIT to approved extracted kit}"
export LD_LIBRARY_PATH="$kit/lib"
out="$PWD/work/closure/stella"; mkdir -p "$out/home"
rom="$PWD/static/candidate/a/I_MINT_LANE_NTSC.bin"
printf '%s  %s\n' 9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde "$rom" | sha256sum -c
HOME="$out/home" "$kit/bin/stella" -fullscreen 0 -vsync 0 -video software -autopause 0 -bs F6 -format NTSC -audio.enabled 0 "$rom" > "$out/stella.log" 2>&1 &
p=$!; trap 'kill "$p" 2>/dev/null || true; wait "$p" 2>/dev/null || true' EXIT
for i in $(seq 1 80); do
 kill -0 "$p"
 w=$("$kit/bin/xdotool" search --onlyvisible --pid "$p" 2>/dev/null | tail -1 || true)
 [[ -n "$w" ]] && break
 sleep .1
done
[[ -n "${w:-}" ]]
"$kit/bin/xdotool" windowfocus "$w"
sleep 1
/usr/bin/magick-im7.q16 import -window "$w" "$out/title.png"
"$kit/bin/xdotool" keydown space
sleep .3
"$kit/bin/xdotool" keyup space
sleep 2
/usr/bin/magick-im7.q16 import -window "$w" "$out/after-fire.png"
kill -0 "$p"
! cmp -s "$out/title.png" "$out/after-fire.png"
sha256sum "$out/title.png" "$out/after-fire.png"
printf 'STELLA_CANDIDATE_PRESENTATION_PASS_BOUNDED\n'
