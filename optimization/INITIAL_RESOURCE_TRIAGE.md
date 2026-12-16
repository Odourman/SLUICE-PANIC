# FISH SLUICE! — OPTIMIZATION I / initial resource triage
2026-12-16. Disposition: OPTIMIZATION_LAB_INITIAL_BASELINE_CONFIRMED / NO_PRODUCT_EDIT / NO_NEW_NATIVE_TEST.
User's explicit conversation mandate grants autonomous ROM/CPU/RAM efficiency optimization. Interpret as a separate experimental lab, not product adoption, release or change of gameplay. Prior MAIN closure and accepted exact I_MINT_LANE remain intact. Authority: MAIN adoption #7542637158; final HEALTH IV closure #7750659783 and bounded addendum #7751108285 (2026-12-15). The 2026-12-14 source registry predates the latter. No other later issue comment was found in 98 comments (page 2 empty).

Baseline: 7e5ed500cdc02707ce32974432b17a9e5efe2867, 16384-byte NTSC F6, SHA256 9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde. Drive file 1HvtSfORq750ye7V6blZlpUenI-WH0C78 metadata size and SHA agree. Fresh decoded actual GitHub health/imint-lane/native_lane.b64 (blob a18b4cb5836a01f068f0edaf574746d97d2ee007), computed SHA256 with a standalone JS implementation (abc known-answer control ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad); ROM and all four bank hashes match published values. This is static analysis, not a native assembly or emulator run.

## Actual byte inventory
Each bank has 4032 bytes before the common 64-byte tail. All four tails byte-identical.
Bank | non-FF | FF | largest contiguous FF run before tail
---|---:|---:|---
0 | 1550 | 2482 | $F688-$FFBF (2360)
1 | 3195 | 837 | $F818-$F8FF (232)
2 | 725 | 3307 | $F2FD-$FFBF (3267)
3 | 0 | 4032 | $F000-$FFBF (4032)

Total pre-tail non-FF 5470; this is a byte-value inventory, NOT live-code size or a proof that every FF byte is unused. Bank3 is all FF except common tail. Historical HEALTH static report confirms no demonstrated active F6Presentation caller. Do not remove tail, change mapper, or treat FF as automatically reclaimable. Retain F6 capacity/format, focus on per-bank usable space and cycles. Any mapper conversion requires a separate user/MAIN decision and qualification; no 8KiB claim.

## Optimization priorities (recommendations, not measured gains)
1. CPU: start with non-visible Update/HUD refresh and repeated calculations; preserve PRNG, BCD saturation, input order, audio timing, frame count. Use the existing exact generated four-bank sources/listings rather than old src/main.asm. HUD visible preparation $F731-$F7A4 is the known 74-cycle conditional bottleneck; approach only after static cycle and TIA write-phase analysis. WSYNC absorbed cycles do not automatically enlarge overscan budget.
2. RAM: 91 allocated ($80-$DA), 13 unallocated ($DB-$E7), 24 reserved stack ($E8-$FF); observed SP $F7, not a universal bound. Existing digit aliases lane/p0ptr/p1ptr/gateMid. Explore liveness/phase aliasing only with real read/write, initialization and stack evidence; do not reduce stack reserve just to inflate a metric. HUD cache is a time/space tradeoff, not automatic waste.
3. ROM: classify code/data/alignment/padding, keep page alignment and common bank trampolines, explore safe source-level reductions or table tradeoffs, not arbitrary removal. Prior TABLE_EQUIV reserve remains excluded absent separate authorization.
4. Accept only demonstrable net benefit with unchanged gameplay, visible output and audio behavior, no raster/stack/timer regression. Separate experiments, report actual per-bank occupied code/data bytes, RAM peak/liveness, conditional WCET and measured cycles; any tradeoff explicit. Stop if no material benefit. Preserve accepted builder/pins and protected refs; experimental native build path separately qualified, never bypass existing validator. Independent VERIFICATION and MAIN decide candidate adoption.

Approved toolchain Drive inventory confirms kit 1ynafxW-TcJlP6iwzGXKZRqyXzIQ43mb7 SHA256 b33c322b4671e0b8343373d859f60b34105e1941a2d64c29c8a41dd44e36794b, official X11 helper 1gRmPef2MdPmMY-9YrJYJRSOFPG-vaeNC. Actual new SMOKE_PASS not run during onboarding/static triage; no new native builds, CPU timing or gameplay tests, no implementation or claimed savings. Historical HEALTH addendum accepted bounded sample: 13/13 262 lines, min INTIM OS18/VB20, SP F7. Previous all-state limits remain. No promotion, E1F, PAL, TABLE_EQUIV, LATE_RAMP, release, merge, tag, human/physical approval. Next stage: exact-source analysis and candidate-specific native qualification within user mandate.
