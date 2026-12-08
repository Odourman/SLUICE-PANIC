# Reproduction guide (local qualified host)

All commands in a disposable copy of the extracted package root. Verify package SHA256, exact manifest, CRC before extraction. `repo/` is the original adopted tree plus corrected wrapper; `ref/adopted.zip` is the unmodified exact tree. `ref/source.zip` is the E1E generator archive, not the adopted wrapper tree. Reference files are selected exact bytes from the two previously verified complete archives (links below); no new runtime evidence asserted. Do not execute archived tool snapshots. `witnesses/` are deliberate contradictory diagnostic copies, NOT validated builds or candidates.

Source archives: independent https://drive.google.com/file/d/1wxXHe397EUNylHMhTVkwzFt81nnOP04n/view (26c1e3086b7f2c9bed08560151fd75eff42a8a7a3cb0b275c450e73f8644cee9), original HEALTH https://drive.google.com/file/d/1IbEvDFm7hQbA7fMFJ0dw6KWvlb_ZxYN6/view (f1eaabfcbd7480cf67c630b9fb4d6c035dabb6a3bf7c4bb1b1f715326b84879b). Retrieve independently if verifying reference origin, check full manifests. Official kit folder https://drive.google.com/drive/folders/1Kk5e-WePyS9Abz8On0nRBGpcWVuBvh4F. Restore actual approved kit archive to `kitzip/kit` (extract tar after ZIP; check both outer and inner hashes and manifest). Use approved unchanged X11 helper from same folder; do not install arbitrary binaries. On supported local profile run:

```
bash atari2600-x11-bootstrap.sh "$PWD/kitzip/kit" "$PWD/new-smoke"
# require actual SMOKE_PASS
mv upstream upstream-delivered
mv candidate candidate-delivered
python -I repo/tools/build_imint.py build ref/source.zip kitzip/kit/bin/dasm upstream
python -I repo/tools/build_imint.py verify upstream
python -I repo/tools/build_imint_lane.py build upstream kitzip/kit/bin/dasm health/implementation/health/imint-lane/source.diff candidate
python -I repo/tools/build_imint_lane.py verify candidate upstream
python tests/test_lane_listing.py "$PWD"
```

Test script saves actual CLI outputs in logs/listing_regression.json; use separate scratch copy to preserve original logs. Expected 2 accepts, 30 rejects incl test-only post-native injection. Fresh output directories must not exist. Reproduce historical false accepts by temporarily copying old.py to `repo/tools/build_imint_lane.py` in disposable copy only (save and restore corrected wrapper); run `python -I repo/tools/build_imint_lane.py verify ref/candidate ref/upstream` and same CLI for each `witnesses/*` folder against `ref/upstream`; all three exit0 for old wrapper. Restore exact corrected wrapper before fresh build and corrected tests. Test script rebinds wrapper identity only as appropriate and rebinds outputs/process/manifest for mutated evidence. No false acceptance is a validated delivery.

To rederive reference hashes, use `python tests/derive_reference.py "$PWD"` on the selected reference copies; compare with logs/reference_hashes.json and independently retrieved archives. The listing header path-only normalization is `build_imint.norm`; raw header equality is an additional gate. Native comparisons and direct eight header/argv/cwd/output bindings in logs/native_comparisons.json and logs/listing_binding.json. Fresh native receipts and process records in `upstream/` and `candidate/`.
