# PACHINKO II – E1 reproduktionspaket
Börja med FINAL_REPORT.md, TEST_MATRIX.tsv, ISSUE_REGISTER.tsv, handoffs/ och WORK_ORDER.txt. Verify `sha256sum -c SHA256SUMS.txt` från paketets rot. Manifest täcker alla payload-filer utom manifestet självt. E1 NTSC 16KiB `698711fbbb8f2a0c71fe86464890d3be35cba312e1df4cdff7653a6adb71bec4`; exakt E1-källarkiv från utvecklingspaketet i reference, A2R-ROM endast negativkontroll. Core binary från E1-leveransen (Linux instrumenterad Stella 6.7.1), inte ny byggning. Python 3 + NumPy + Pillow, ffmpeg för video, lämpliga Linux shared libraries. Native DASM och Gopher via separat GitHub CI 46164217410. Raw data separerar naturliga controller-only, framtvingade tillstånd och modell. Loggar sparar även misslyckade försök. Reproducerbarhet förutsätter kompatibel kärna/ABI; timestamps och runtime kan variera. Ingen garanti att alla testverktyg kör på annan OS-miljö.

Exempel från roten (välj ny outputmapp för att bevara original):
```
SO="$PWD/tools/stella_closure.so"
python tools/natural.py "$SO" rerun/classic classic 101 250000
python tools/natural.py "$SO" rerun/expert expert 202 250000
python tools/natural.py "$SO" rerun/reactive reactive 303 250000
python tools/natural.py "$SO" rerun/chaos chaos 404 250000
python tools/natural.py "$SO" rerun/held held 606 6000
python tools/natural.py "$SO" rerun/novice novice 707 12000
python tools/forced.py "$SO" rerun/forced
python tools/witness.py "$SO" rerun/witness_e1
python tools/witness.py "$SO" rerun/witness_a2r reference/A2R_CONTROL_NTSC.bin
python tools/bonus_seeds.py "$SO" rerun/bonus
python tools/visual.py "$SO" rerun/visual
python tools/pixel_agent.py "$SO" rerun/pixel4 4 801 12000
python tools/pixel_agent.py "$SO" rerun/pixel12 12 802 12000
python tools/input_edges.py "$SO" rerun/input
python tools/opposed.py "$SO" rerun/opposed
python tools/replay.py "$SO" raw/expert rerun/replay 8192
python tools/video.py "$SO" rerun/video
python tools/analyze.py
python tools/bus_audit.py
python tools/fairness.py "$SO"
```
De tre analysverktygen läser sparade raw/ och skriver analysis/; kör i en arbetskopia. Pixel-agenten läser färgdata från originalets raw/visual/pixels.json. `states.bin.gz`: 130-byte records (little-endian 16-bit inputmask + 128 RAM-byte); `inputs.u16le` samma mask, bitindex libretro joypad. Busstrace record little endian 25 byte enligt NumPy dtype i tools (cy u64, pc/addr/flags/line/clock u16, bank/w/val/a/x/y/sp u8). Ingen fysisk test eller all-path proof. Råtrace-sticka och modell har olika evidensstatus. `raw/negative` tidigt kontrollförsök, `raw/witness_a2r` förbättrad historisk kontroll. V1 pixelagentens klassificeringsproblem sparat; v2 är ny testmetod. Ingen release eller produktändring.
