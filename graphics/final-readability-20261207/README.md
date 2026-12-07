# FISH SLUICE! — final visual readability diagnostics
GRAPHICS_FINAL_READABILITY_RECOMMENDED: I_MINT only as diagnostic advice, not a product candidate. Base fa385d6e0305617c3cde27898a1934daf0b956a3, no product changes. MAIN authorization #7494690463. Read FINAL_REPORT.md and HANDOFF_MAIN_II.md.

Complete ZIP, 9435826 bytes, 1977 manifest entries, SHA256 0e75d58eca2a33e3d480b41c67eb5ba94a913dbcf35f952c1bd6d2295a60dea1: https://drive.google.com/file/d/1Qq1WNYOvLMhghnAtbm5PccgWLw9p6J9q/view . Drive folder https://drive.google.com/drive/folders/1_wT9G9TY-QwVu4IwI3d-ooANtEn6WdLg . All package bytes are also committed in sixteen binary pieces in archive/ because the connector rejected the single 9.4 MB blob. Each blob SHA matched the locally computed Git blob hash. Reassemble without repacking:

```sh
cd archive
sha256sum -c PART_SHA256SUMS.txt
cat FISH_SLUICE_GRAPHICS_FINAL_READABILITY_20261207.zip.part[0-9][0-9] > ../FISH_SLUICE_GRAPHICS_FINAL_READABILITY_20261207.zip
cd ..
echo '0e75d58eca2a33e3d480b41c67eb5ba94a913dbcf35f952c1bd6d2295a60dea1  FISH_SLUICE_GRAPHICS_FINAL_READABILITY_20261207.zip' | sha256sum -c
unzip FISH_SLUICE_GRAPHICS_FINAL_READABILITY_20261207.zip -d package
cd package && sha256sum -c SHA256SUMS.txt
```
I_MINT diagnostic ROM SHA256 c41086b4911f3ab9ad26437a8c810b027dc723ef9a0ef221ce770740c8bdab7f. No E1F, no PAL, no merge/tag/release/promotion. Separate MAIN authorization required.
