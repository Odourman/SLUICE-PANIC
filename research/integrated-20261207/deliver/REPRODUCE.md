# Reproduction guide (research only)
Extract ZIP into a new directory. Verify `sha256sum -c SHA256SUMS.txt` (manifest excludes itself). The package is laid out with the research scripts at root, reports/model output in `deliver/`, isolated diagnostics in `diagnostics/` and input archive subsets in `evidence/`. It deliberately does not bundle the approved executable toolchain or all historical archives. Fetch exact source archives by the Drive IDs and SHA-256 in RESEARCH_REPORT.md, verify their manifests, and extract to `evidence/verification`, `evidence/balance`, `evidence/e1e`. Keep all protected product source read-only. Source subset bundled here suffices for most host computations; full archives needed for qualification/replay and audit. Restore official toolchain ZIP and X11 helper using exact Drive folder and helper links from MAIN. Verify package SHA and nested manifest. In original environment kit executable was at `kit/kit/bin/dasm` relative to root; run official X11 helper and original bootstrap, save actual `smoke.log` containing `SMOKE_PASS`, do not reuse supplied log as a new pass. Run Python 3 with numpy and Pillow; libretro observer/standard from verified original archive, never use arbitrary binary. Exact working directory is package root. Native DASM was invoked with `-f3 -DTV=0` per bank. 

Commands (diagnostic-only, no publication/promotion):
```
python qualify.py standard
python qualify.py stella_closure
python build_diagnostics.py
python evidence/verification/out/wcet_prior.py diagnostics/LANE_PROBE diagnostics/LANE_PROBE/wcet
python evidence/verification/out/wcet_late.py diagnostics/TABLE_EQUIV_PROBE diagnostics/TABLE_EQUIV_PROBE/wcet
python replay_diagnostics.py BASE_REBUILD 1
python replay_diagnostics.py LANE_PROBE 1
python replay_diagnostics.py TABLE_EQUIV_PROBE 1
python replay_diagnostics.py VISUAL_PROBE 1
python visual_ram_check.py
python palette_probe.py baseline "$PWD/diagnostics/BASE_REBUILD/SLUICE_PANIC_NTSC.bin"
python palette_probe.py visual "$PWD/diagnostics/VISUAL_PROBE/SLUICE_PANIC_NTSC.bin"
python analyze_models.py
```
Check qualify.py argument convention in source; it expects one core basename without .so. Palette chart `palette_all.asm` was assembled using native DASM, rendered by recovered qualified core, screenshot at callback 12. Supplied actual chart can be reused for host analysis. For historic forced witnesses invoke the archived oracle per candidate as follows:
```
for name in BASE_REBUILD LANE_PROBE TABLE_EQUIV_PROBE VISUAL_PROBE LANE_TABLE_PROBE; do
  export BAL_ROM="$PWD/diagnostics/$name/SLUICE_PANIC_NTSC.bin"
  export BAL_SHA=$(sha256sum "$BAL_ROM" | cut -d' ' -f1)
  python evidence/verification/out/forcedtools/tools/forced_flow.py "$PWD/evidence/verification/out/stella_closure.so" "$PWD/historical_new/$name" control
done
```
The included script and outputs use the prior verifier's actual cases, explicitly forced, not natural reachability proof. Replays use archive controller masks from reset with no RAM edits; color screenshots are forced. Timing model is a reused conservative analyzer, not a proof independent of its assumptions. The initial broader replay was interrupted, not a completed test; reduced replay script and logs are included. Initial wrong table label result is preserved separately. Some screenshots and raw output names are generated dynamically by core. No human or physical evidence is fabricated. Reproduction requires fresh toolchain qualification and independent verification before any product work.
