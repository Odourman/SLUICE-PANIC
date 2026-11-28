import sys,pathlib,ctypes as C, numpy as np,os,json,gzip
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent.parent;out=pathlib.Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True);c=Core(sys.argv[1],str(root/'SLUICE_PANIC_RC5_E1_NTSC.bin'),out,0);trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int;dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);p=out/'bus.tmp';f=0;records=[]
def run(k):
 global f
 before=c.memory();assert trace(os.fsencode(p))==0;c.run(set(k),f);assert trace(None)==0;z=np.fromfile(p,dtype=dt);a=z['addr']&0x1fff;sw=[int(x) for x in z[(z['w']==0)&(a==0x280)&(z['flags']==8)]['val']];r=c.memory();records.append(dict(frame=f,keys=k,swcha=sw,keeper_before=before[3],keeper_after=r[3],mode=r[0],oldDir=r[26],moveDelay=r[27]));(out/f'frame_{f}.bus.gz').write_bytes(gzip.compress(p.read_bytes())) if f>=8 else None;f+=1
for _ in range(4):run([])
run([2]);run([]);run([0]);run([])
for k in ([5],[],[4,5],[],[4],[],[4,5],[],[5],[],[4,5],[],[4],[],[4,5]):run(k)
c.close();p.unlink();(out/'result.json').write_text(json.dumps(dict(info=c.info,records=records),indent=2));print(json.dumps(records[8:],indent=1))
