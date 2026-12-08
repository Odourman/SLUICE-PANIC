#!/usr/bin/env python3
"""Actual source-built color mutant as sensitivity control, never a candidate."""
from pathlib import Path
import hashlib,sys,ctypes as C,json,subprocess,tempfile,shutil
import numpy as np
P=Path.cwd();sys.path.insert(0,str(P/'research/evidence/e1e'));from stella_libretro import Core
D=P/'evidence/pixel_negative';D.mkdir(exist_ok=False);source=P/'candidate/a';ref=source/'I_MINT_LANE_NTSC.bin'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(ref)=='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'
with tempfile.TemporaryDirectory(dir=P) as w:
 w=Path(w);s=(source/'bank1.asm').read_text();old='    lda #$0A\n    ldy flashTimer';new='    lda #$46\n    ldy flashTimer';assert s.count(old)==1;(w/'bank1.asm').write_text(s.replace(old,new));d=P/'kitwrap/kit/bin/dasm';assert sha(d)=='cfb23732297a4fe1c8d4a78d44206037d97733aedb2772503bbf029a4aa91291';p=subprocess.run([str(d),str(w/'bank1.asm'),'-f3','-DTV=0',f'-o{w}/bank1.bin'],capture_output=True,check=True);(D/'assemble.log').write_bytes(p.stdout+p.stderr);mut=w/'NOT_PRODUCT.bin';mut.write_bytes(b''.join((w/'bank1.bin').read_bytes() if i==1 else (source/f'NTSC_bank{i}.bin').read_bytes() for i in range(4)));delta=[i for i,(a,b) in enumerate(zip(ref.read_bytes(),mut.read_bytes())) if a!=b];assert len(delta)==1
 # Run each core in an independent process to avoid reuse of globals.
 child='''import sys,pathlib,ctypes as C,numpy as np\nfrom stella_libretro import Core\nrom,out,so=sys.argv[1:];out=pathlib.Path(out);out.mkdir();c=Core(so,rom,out,0)\nfor f in range(160):\n c.run({0} if f==112 else set(),f)\n if f==159: c.snapshot(f);(out/'pixels.bin').write_bytes(c.pixels)\nc.close()\n'''
 (w/'run.py').write_text(child)
 import os
 e=dict(os.environ,PYTHONPATH=str(P/'research/evidence/e1e'))
 for name,rom in [('ref',ref),('mutant',mut)]:
  q=subprocess.run([sys.executable,str(w/'run.py'),str(rom),str(D/name),str(P/'core/standard.so')],env=e,capture_output=True,check=True);(D/f'{name}.log').write_bytes(q.stdout+q.stderr)
 a=np.frombuffer((D/'ref/pixels.bin').read_bytes(),dtype=np.uint32);b=np.frombuffer((D/'mutant/pixels.bin').read_bytes(),dtype=np.uint32);n=int((a!=b).sum());assert n>0
 r={'classification':'source-built diagnostic mutant NOT PRODUCT; not candidate','reference':sha(ref),'mutant':sha(mut),'changed_offsets':delta,'different_native_pixel_words':n,'frame':159,'positive_detection':True};(D/'result.json').write_text(json.dumps(r,indent=2));print(r)
