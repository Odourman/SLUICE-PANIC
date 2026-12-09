import pathlib,hashlib,sys,json,ctypes as C,numpy as np
from stella_libretro import Core
p=pathlib.Path(__file__).parent; rom=p/'FISH_SLUICE_I_MINT_LANE_NTSC.bin'; assert hashlib.sha256(rom.read_bytes()).hexdigest()=='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'
core=p.parent/'verification/health/core'/sys.argv[1]; out=p/'qualify'/core.stem;out.mkdir(parents=True,exist_ok=True);c=Core(str(core),str(rom),out,360);rows=[];ivs=[];last=None
obs=core.stem=='stella_closure'
if obs:
 t=c.lib.retro_closure_trace;t.argtypes=[C.c_char_p];t.restype=C.c_int
 dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);tmp=out/'trace.bin'
for f in range(360):
 keys={2} if f==15 else {0} if f==30 or f>=60 and f%19==0 else {4} if f%31==0 and f>=60 else {5} if f%29==0 and f>=60 else set()
 if obs and 100<=f<116:assert t(str(tmp).encode())==0
 c.run(keys,f);r=c.memory();rows.append([sum(1<<k for k in keys),r[:91].hex(),hashlib.sha256(c.pixels or b'').hexdigest()])
 if obs and 100<=f<116:
  assert t(None)==0;z=np.fromfile(tmp,dtype=dt);a=z['addr']&0x1fff;v=z[(z['w']==1)&((a&0x1280)==0)&((a&63)==0)&((z['val']&2)!=0)]['cy']
  for x in v:
   x=int(x)
   if last is not None:ivs.append(x-last)
   last=x
  if f==100:tmp.rename(out/'sample_bus.bin')
c.close();(out/'rows.json').write_text(json.dumps(rows));(out/'result.json').write_text(json.dumps(dict(info=c.info,callbacks=len(rows),intervals=ivs,pcm=hashlib.sha256((out/'tia_audio.wav').read_bytes()).hexdigest()),indent=2));print(core.stem,len(rows),ivs)
