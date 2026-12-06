#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
name=$1; rom=$2; d="$root/checkpoint/gopher_isolated/$name";mkdir -p "$d/home";export HOME="$d/home" XDG_CONFIG_HOME="$d/config" XDG_DATA_HOME="$d/data"; mkdir -p "$XDG_CONFIG_HOME" "$XDG_DATA_HOME";cd "$d"
"$root/tool/kit/bin/gopher2600" regress add -frames 1800 "$rom" >add.log 2>&1
"$root/tool/kit/bin/gopher2600" regress run >run.log 2>&1
grep -q '1 success, 0 fail' run.log
printf '%s\n' "GOPHER_BOOT_TITLE_IDLE_PASS $name"
