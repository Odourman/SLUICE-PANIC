# HEALTH IV — final evidence addendum

MAIN III #7750659783 closed the campaign during takeover: CLOSED_WITH_LIMITATIONS / ON_DEMAND_STANDBY. Original FINAL_HEALTH_AUDIT_INCONCLUSIVE retained; no reopening or independent sign-off. This records directed work already performed under #7750227895. No new confirmed material defect. Exact I_MINT_LANE NTSC F6, 16384 bytes, SHA-256 9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde. No product files changed.

Complete self-contained ZIP includes full report, all 43 sections with original status labels preserved (7 PASS, 33 PASS_WITH_LIMITATIONS, 2 NOT_RUN, 1 NOT_APPLICABLE), RAM lifetime, risk/cleanup inventories, scripts, raw outputs, exact ROM, prior complete evidence archive and fresh approved-toolchain smoke outputs. SHA-256 a07ef2e50541ebeacf52a02695a224b5c1b71656ce3f23150c80e4ace58383d9, 365744 bytes, 204/204 manifest, CRC PASS after Drive readback. [Drive copy](https://drive.google.com/file/d/1KrOO8V-wKDiUfsIR5znuGRtqpl7t255z/view).

New bounded evidence:
- Approved kit 50/50; unchanged official helper, ordinary Xvfb, actual SMOKE_PASS, DASM/Stella/Gopher.
- 7 native Gopher RAM traces, 1699 reads + 829 writes, all 91 allocated addresses touched, no poisoned-set read-before-write or reserved DB..E7 access. Two untraced controls match.
- 137 indexed instructions, 189 branches, 66 JSR; 32 intended common-tail hotspot rows, no unintended candidate within stated valid-state bus model.
- 129024 mode/level/phase combinations, 258048 actual bank0 py65 subpaths; min spawn gap 8, max step 3, conditional minimum unresolved pair separation 5. Error/reset cancels pair. Injected concurrency not established as naturally reachable.
- 13 directed native fixtures, 13/13 262-line reports, min INTIM at first WaitOS 18 / WaitVB 20, TIMINT false; conservative remaining cycles to INTIM=1 1024/1152. Actual SP F7. Previous conditional/sampled visible max 74/76 reused; no fresh pre-WSYNC cycle measurement.
- Clean score 999450 -> 999550 -> 999999, level12->13, lives2->3; dirty 999550, lives2. Three consecutive audio priority/retrigger sequences tested; earlier actual PCM remeasured, not fresh recording/listening.
- No universal all-path, silicon or natural-state proof; no human/physical/PAL test. Initial diagnostic oracle/timing errors disclosed in full report.

MAIN retains decision authority. No product edit, optimization, balance change, promotion, merge, tag or release.
