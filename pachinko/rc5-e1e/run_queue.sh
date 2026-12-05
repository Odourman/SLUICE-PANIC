#!/bin/bash
set -euo pipefail
cd /mnt/data/e1e_stress
run(){ p=$1; v=$2; s=$3; n=$4; shift 4; python tools/campaign_e1e.py "$p" "$v" "$s" "$n" "raw/$p" "$@" >"raw/$p.log" 2>&1; }
case "$1" in
1) run expert 1 6011 216000; run beginner 0 6012 50000; run risk_taker 1 6013 50000;;
2) run experienced 0 6021 200000; run casual 0 6022 50000; run panicker 1 6023 50000;;
3) run pixel_fast 1 6031 50000; run pixel_slow 0 6032 50000; run chaotic 1 6033 50000; run saboteur 0 6034 40000;;
4) run video 0 6041 18000 --video; run score_hunter 1 6042 50000; run perfectionist 0 6043 50000; run exploiter 1 6044 50000; run distracted 0 6045 40000;;
esac
