#!/usr/bin/env bash
# Host-only adapter; real Xorg dummy display, not Xvfb.
set -euo pipefail
size=1024x768
while [[ $# -gt 0 ]]; do case "$1" in -a) shift;; -s) if [[ "$2" =~ ([0-9]+)x([0-9]+)x24 ]]; then size="${BASH_REMATCH[1]}x${BASH_REMATCH[2]}"; fi; shift 2;; *) break;; esac; done
case "$size" in 640x480) mode='25.175 640 656 752 800 480 490 492 525';;1024x768) mode='65 1024 1048 1184 1344 768 771 777 806';;*) exit 2;;esac
d=$(mktemp -d); pid=''; trap 'if [[ -n "$pid" ]];then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi; rm -rf "$d"' EXIT
cat > "$d/x.conf" <<CFG
Section "Device"
 Identifier "dummy"
 Driver "dummy"
 VideoRam 16384
EndSection
Section "Monitor"
 Identifier "monitor"
 HorizSync 5-1000
 VertRefresh 5-200
 Modeline "$size" $mode
EndSection
Section "Screen"
 Identifier "screen"
 Device "dummy"
 Monitor "monitor"
 DefaultDepth 24
 SubSection "Display"
  Depth 24
  Modes "$size"
 EndSubSection
EndSection
CFG
exec 8>/tmp/mellanrum-x11.lock
flock 8
for num in $(seq 173 190); do [[ ! -e /tmp/.X${num}-lock ]] && break; done
touch "$d/auth"
xauth -f "$d/auth" add "127.0.0.1:$num" . "$(python3 -c 'import secrets;print(secrets.token_hex(16))')"
/usr/lib/xorg/Xorg ":$num" -noreset -nolisten unix -listen tcp -auth "$d/auth" -config "$d/x.conf" -logfile "$d/x.log" >"$d/server.log" 2>&1 8>&- & pid=$!
export DISPLAY="127.0.0.1:$num" XAUTHORITY="$d/auth"
for x in $(seq 1 50); do
 kill -0 "$pid" 2>/dev/null || { cat "$d/server.log" >&2; exit 1; }
 if xdpyinfo >"$d/probe" 2>/dev/null; then break; fi
 sleep .1
done
[[ "$(awk '/dimensions:/{print $2;exit}' "$d/probe")" == "$size" ]]
flock -u 8
"$@"
