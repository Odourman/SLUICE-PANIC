# BUILD QUALIFICATION I — implementation checkpoint
Authority issue #10 comment 7780675656. **DRAFT_IMPLEMENTATION / NATIVE_DIAGNOSTIC_EXACT / QUALIFICATION_INCOMPLETE / RETAIN_I_MINT_LANE.**

The candidate-specific wrapper adds a pinned exact-position unified source patch interpreter, using the three frozen patch blobs. The unchanged legacy LANE validator verifies both upstream and LANE deliveries before use. The independent delta archive supplies frozen complete source, bank, symbol, and normalized listing hashes. The wrapper's production build calls the unchanged qualified tool snapshot and publishes only after verification and atomic no-replace. No existing product file or pin is modified. The new implementation has not passed the full production build on a qualified host.

Inputs actually downloaded:
- LANE correction ZIP https://drive.google.com/file/d/1wd80KviQXLuVohYPYYf9D0f7eIjCnF2w/view SHA256 f0735696c12a466b1fc7ad1f9cd0821eb9a38cfa4ebfae0ae222f0a99d0d94b0, 724 manifest entries matched.
- Independent delta ZIP https://drive.google.com/file/d/15J1yoySbbcL2NgmVXCrm9nLQFwjhGPMG/view SHA256 d4a57152e64fccde9c3c7839199e38ccfa7a62f51c5395ee883779c1ba05f5d1, 565 manifest entries matched.
- Existing legacy CLI verify: exit 0. Both archived candidate pairs match new exact source transform and complete pins.
- Official DASM cfb23732297a4fe1c8d4a78d44206037d97733aedb2772503bbf029a4aa91291, kit b33c322b4671e0b8343373d859f60b34105e1941a2d64c29c8a41dd44e36794b.
- Actual production build rejected at qualified Python version, exit 1, no output. This executor has Python 3.12.16 and lacks Xvfb/xvfb-run. Prior accepted SMOKE_PASS is historical.

Diagnostic native builds: two fresh four-bank sets, all eight native DASM exits 0, both 16384-byte ROMs SHA256 3e2975caca2072e95bf54273e43fc25ccfc3def402e64e6a417090bd7d83ce0c, all 32 source/bin/sym/list comparisons exact against independent pins. Repeated through the included diagnostic script, same results. Ten component negative cases rejected (modified source, bank, symbol, ROM, empty/missing/modified/wrong header/wrong bank listing, wrong patch). Wrong live profile rejected by production CLI. No qualification receipt issued; no claim of full coordinated receipt/manifest negative campaign. No new gameplay or emulator testing; no new SMOKE_PASS on this host.

## Reproduce

Extract the two exact input archives as separate directories. Retain the approved source tree and unmodified legacy tools. Use the approved toolchain and exact prior qualified local profile; fresh smoke is a qualification gate. Then run:

```
/opt/pyvenv/bin/python tools/build_hud_fast_ram2_bcd.py build LANE_ARCHIVE/upstream LANE_ARCHIVE/candidate KIT/bin/dasm NEW_OUTPUT
/opt/pyvenv/bin/python tools/build_hud_fast_ram2_bcd.py verify LANE_ARCHIVE/upstream LANE_ARCHIVE/candidate NEW_OUTPUT
```

Diagnostic only (not the qualification command):
```
python3 build-qualification/hud-fast-ram2-bcd/diagnostic_test.py LANE_ARCHIVE/upstream LANE_ARCHIVE/candidate KIT/bin/dasm NEW_DIAGNOSTIC
```

Remaining: qualified host and fresh smoke as applicable, full clean production build/standalone verify, complete negative matrix including coordinated receipt/manifest changes, review process/receipt semantics and exact inventory, complete final evidence and independent VERIFICATION. No promotion or adoption.
