#!/bin/bash
cd /mnt/data/e1e_stress
so="$PWD/reference/health/cores/stella_closure.so"
python tools/input_edges_e1e.py "$so" raw/input_edges >raw/input_edges.log 2>&1
python tools/opposed_e1e.py "$so" raw/opposed >raw/opposed.log 2>&1
python tools/witness_e1e.py "$so" raw/witness "$PWD/E1E.bin" >raw/witness.log 2>&1
python tools/forced_e1e.py "$so" raw/forced >raw/forced.log 2>&1
python tools/video_e1e.py "$so" raw/video_b >raw/video_b.log 2>&1
python tools/animation_e1e.py raw/animation >raw/animation.log 2>&1
python tools/campaign_e1e.py expert 1 601 18000 raw/longplay_d --rom E1D --replay raw/video/inputs.u16le >raw/longplay_d.log 2>&1
