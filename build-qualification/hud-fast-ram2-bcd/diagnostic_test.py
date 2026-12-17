"""Diagnostic-only native build and component checks; never emits qualification receipt."""
import argparse, pathlib, shutil, subprocess, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import build_hud_fast_ram2_bcd as c

def main():
 p=argparse.ArgumentParser()
 for name in ('upstream','lane','dasm','out'): p.add_argument(name,type=pathlib.Path)
 a=p.parse_args()
 up,base,dasm,out=(getattr(a,n).resolve() for n in ('upstream','lane','dasm','out'))
 c.trusted_inputs(up,base); c.same(c.digest(dasm),c.v3.DASM,'DASM hash')
 patches=c.patch_bytes(c.PATCHROOT); out.mkdir()
 for n in 'ab':
  d=out/n; d.mkdir()
  src,_=c.transformed(base/n,patches)
  for name,raw in src.items(): (d/name).write_bytes(raw)
  for i in range(4):
   p=d/f'bank{i}'; argv=[str(dasm),str(p.with_suffix('.asm')),'-f3','-DTV=0',f'-o{p}.bin',f'-l{p}.lst',f'-s{p}.sym']
   q=subprocess.run(argv,cwd=d,env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'},capture_output=True,timeout=60)
   p.with_suffix('.log').write_bytes(q.stdout+q.stderr)
   print(argv,q.returncode); c.same(q.returncode,0,'native exit'); c.same(c.digest(dasm),c.v3.DASM,'DASM hash')
  (d/'rom.bin').write_bytes(b''.join((d/f'bank{i}.bin').read_bytes() for i in range(4)))
  c.check_pair(d,base/n,patches,d)
  print(n,c.digest(d/'rom.bin'),'all four source/bin/sym/list pins match')
 def expect_reject(label,fn):
  try: fn()
  except (ValueError,OSError) as exc: print('REJECT',label,str(exc)); return
  raise RuntimeError('unexpected acceptance '+label)
 with tempfile.TemporaryDirectory() as t:
  w=pathlib.Path(t)
  for name,mode in [('bank0.asm','append'),('bank0.bin','flip'),('bank1.sym','append'),('rom.bin','flip'),('bank2.lst','empty'),('bank2.lst','missing'),('bank2.lst','append'),('bank2.lst','header'),('bank3.lst','wrongbank')]:
   d=w/'case'; shutil.copytree(out/'a',d); f=d/name
   if mode=='missing': f.unlink()
   elif mode=='empty': f.write_bytes(b'')
   elif mode=='append': f.write_bytes(f.read_bytes()+b'\n')
   elif mode=='flip':
    raw=f.read_bytes(); f.write_bytes(bytes([raw[0]^1])+raw[1:])
   elif mode=='header': f.write_bytes(f.read_bytes().replace(b' LEVEL 1 PASS 2',b' LEVEL 1 PASS 1',1))
   else: f.write_bytes((d/'bank2.lst').read_bytes())
   expect_reject(f'{name}:{mode}',lambda:c.check_pair(d,base/'a',patches,out/'a'))
   shutil.rmtree(d)
  d=w/'patches'; shutil.copytree(c.PATCHROOT,d)
  f=d/'HUD_FAST.diff'; f.write_bytes(f.read_bytes()+b'\n')
  expect_reject('wrong patch identity',lambda:c.patch_bytes(d))
 print('DIAGNOSTIC_ONLY: host profile not qualified; no production receipt')
if __name__=='__main__': main()
