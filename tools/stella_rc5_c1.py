"""RC5-C1-aware smoke; preserve original test."""
from pathlib import Path
s=Path("tests/stella_libretro.py").read_text()
for old,new in [
 ('all(k<=6 for k in s["kind"])','all(k<=8 for k in s["kind"])'),
 ('bonus=g("bonusTimer"))','bonus=g("bonusTimer"),flashTimer=g("flashTimer"))'),
 ('elif f>stop and s["mode"]==2 and not restart:', 'elif f>stop and s["mode"]==2 and not restart and s["flashTimer"]==0:')]:
 assert s.count(old)==1,old
 s=s.replace(old,new)
exec(compile(s,"tests/stella_libretro.py+RC5-C1","exec"))
