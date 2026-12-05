"""Actual diagnostic negative controls, never product candidates."""
import pathlib,hashlib,json,gzip,ctypes as C
from stella_libretro import Core
r=pathlib.Path(__file__).resolve().parent.parent;out=r/'raw/negative_new';out.mkdir(exist_ok=True);p=r/'E1E.bin';a=p.read_bytes();assert hashlib.sha256(a).hexdigest()=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b';so=r/'reference/health/cores/stella_closure.so'
# Locate actual immediate lda #3; sta lives ($81), verify unique location in bank0.
loc=[i for i in range(4093) if a[i:i+4]==bytes([0xa9,3,0x85,0x81])];assert len(loc)==1,loc;b=bytearray(a);b[loc[0]+1]=2;life=out/'MUTANT_START_LIVES_NOT_PRODUCT.bin';life.write_bytes(b)
# Existing HEALTH title diagnostic mutation, independently rerun.
title=r/'reference/health/test/NEGATIVE_TITLE_MUTATION_NOT_PRODUCT.bin';print('lives',loc,'title diff',sum(x!=y for x,y in zip(title.read_bytes(),a)))
records={}
for label,rom in [('exact',p),('mutant_lives',life),('mutant_title',title)]:
 dest=out/label;dest.mkdir(exist_ok=True);c=Core(str(so),str(rom),dest,0);rows=[]
 for f in range(30):
  c.run({0} if f==8 else set(),f);mem=c.memory();rows.append(dict(frame=f,ram=mem[:91].hex(),pixel=hashlib.sha256(c.pixels or b'').hexdigest(),lives=mem[1],mode=mem[0]))
  if f in (5,9,20):c.snapshot(f)
 c.close();records[label]=rows
base=records['exact'];checks={'life_mutant_detected':any(x['mode']==y['mode']==1 and x['lives']!=y['lives'] for x,y in zip(base,records['mutant_lives'])),'title_mutant_detected':any(x['pixel']!=y['pixel'] for x,y in zip(base,records['mutant_title']) if x['frame']<8)}
(out/'result.json').write_text(json.dumps(dict(checks=checks,life_offset=loc[0]+1,life_mutant_sha256=hashlib.sha256(life.read_bytes()).hexdigest(),title_mutant_sha256=hashlib.sha256(title.read_bytes()).hexdigest(),records=records),indent=2));print(checks)
