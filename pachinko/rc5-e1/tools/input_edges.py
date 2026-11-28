import sys,pathlib,hashlib,json,gzip,struct,collections,wave,random,numpy as np,ctypes as C,os
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent.parent;out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);rom=root/'SLUICE_PANIC_RC5_E1_NTSC.bin';c=Core(sys.argv[1],str(rom),out,16000);assert c.info['rom_sha256']=='698711fbbb8f2a0c71fe86464890d3be35cba312e1df4cdff7653a6adb71bec4';f=0;checks=[];events=[];inputs=bytearray();raw=gzip.open(out/'states.bin.gz','wb',compresslevel=1);trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int;dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);tmp=out/'bus.tmp';hist=collections.Counter();last=None;lastf=-2;minsp=255;reserve=0;trace_count=0;audio_regs=collections.Counter();alias_reads=alias_writes=0;bankhist=collections.Counter();p=None

def step(keys=(),trace_it=False):
 global f,p,last,lastf,minsp,reserve,trace_count,alias_reads,alias_writes
 if trace_it:assert trace(os.fsencode(tmp))==0
 c.run(set(keys),f);r=c.memory();mask=sum(1<<k for k in keys);inputs.extend(struct.pack('<H',mask));raw.write(struct.pack('<H',mask)+r)
 if trace_it:
  assert trace(None)==0;z=np.fromfile(tmp,dtype=dt);trace_count+=1;a=z['addr']&0x1fff;w=z['w']==1;vs=z[w&((a&0x1280)==0)&((a&63)==0)&((z['val']&2)!=0)]['cy'];
  if f!=lastf+1:last=None
  for v in vs:
   v=int(v)
   if last is not None and v>last:hist[v-last]+=1
   last=v
  lastf=f;minsp=min(minsp,int(z['sp'].min()));reserve+=int((w&(a>=0xdb)&(a<=0xe7)).sum());bankhist[int(((a>=0x1ff6)&(a<=0x1ff9)).sum())]+=1
  al=((a&0x1280)==0x80)&((a&0x7f)>=40)&((a&0x7f)<=45);alias_reads+=int((al&~w&(z['flags']==8)).sum());alias_writes+=int((al&w).sum());tia=w&((a&0x1280)==0)&((a&63)>=0x15)&((a&63)<=0x1a)
  for q in z[tia]:audio_regs[hex(int(q['addr']&63))]+=1
  if f%50==0 or (p and (p[0]!=r[0] or p[1]!=r[1])):(out/f'trace_{f:06}.bus.gz').write_bytes(gzip.compress(tmp.read_bytes()))
 if p and (p[0]!=r[0] or p[1]!=r[1] or p[86]!=r[86] or p[32] and not r[32]):events.append([f,mask,r[:40].hex(),r[86:91].hex()])
 f+=1;p=r;return r

def check(name,ok,detail=None):checks.append(dict(name=name,pass_=bool(ok),frame=f-1,detail=detail));print(name,bool(ok),detail,flush=True)
for i in range(4):step((),True)
r=step([2]);v=r[86]
for i in range(3):step([2])
r=step([2,0]);check('historical held SELECT + FIRE starts intended mode',r[0]==1 and r[86]==v,[v,r[86]])
for i in range(1200):
 r=step((),i%200<3)
 if r[0]==2 and r[32]==0:break
check('natural Game Over',r[0]==2 and r[32]==0)
r=step([2],True);check('fresh SELECT after RC2 historical sequence switches',r[0]==0 and r[86]==(v^1),[v,r[86]])
r=step();r=step([2,3,0],True);check('simultaneous RESET+SELECT+FIRE prioritizes reset',r[0]==1 and r[86]==(v^1) and r[1]==3 and r[25]==1,[r[0],r[86],r[25]])
rr=[step([3,2,0]) for _ in range(25)];check('held RESET only edge (phase advances)',len({x[24] for x in rr})>1 and all(x[86]==v^1 for x in rr))
r=step();g=r[4];keeper=r[3];vals=[step([0])[4] for _ in range(24)];check('held FIRE toggles once',all(x==g^(1<<keeper) for x in vals),[g,vals[0],vals[-1]])
r=step();k=r[3];rr=[step([4,5])[3] for _ in range(24)];check('opposite UP+DOWN neutral',all(x==k for x in rr),[k,rr[-1]])
r=step();r=step([2],True);v=r[86];death=None
for i in range(1800):
 r=step([2],i%150<2 or (p and p[0]==2 and p[32] in (1,2,95,96)))
 if r[0]==2 and death is None:death=f-1
 if r[0]==2 and r[32]==0:break
check('held SELECT across entire gameplay/death does not switch',r[0]==2 and r[86]==v,[death,r[0],r[86]])
r=step([2]);check('still held SELECT after collapse does not switch',r[0]==2 and r[86]==v)
# Long static game over with no input except continued held SELECT, then release.
r=step();s=r[8:11];best=r[88:91];start=f;viol=0;pix=[]
for i in range(3600):
 r=step((),i%600<3);viol+=int(r[0]!=2 or r[8:11]!=s or r[88:91]!=best)
 if i in (0,1800,3599):pix.append(hashlib.sha256(c.pixels).hexdigest());c.snapshot(f-1)
check('static Game Over 3600 frames retains final score/best',viol==0,[viol,pix]);check('static screen stable hashes',len(set(pix))==1,pix)
r=step([2],True);check('fresh SELECT after held regression switches mode',r[0]==0 and r[86]==v^1,[v,r[86]])
r=step();r=step([0]);check('fresh FIRE restarts with 3 lives and preserved record',r[0]==1 and r[1]==3 and r[88:91]==best)
# Fresh mode selection during a natural collapse is intentional; record the semantics rather than assume 96 frames when user interrupts.
for i in range(2000):
 r=step((),i%200<3)
 if r[0]==2 and r[32]>0:break
if r[0]==2 and r[32]>0:
 v=r[86];timer=r[32];r=step([2],True);check('intentional fresh SELECT interrupts collapse to title',r[0]==0 and r[86]==v^1,[timer,r[0]])
else:check('natural collapse for SELECT interrupt',False)
# Immediate RESET during later collapse preserves best, starts new game by deliberate switch.
r=step();r=step([0]);
for i in range(2000):
 r=step((),i%200<3)
 if r[0]==2 and r[32]>0:break
if r[0]==2 and r[32]>0:
 best=r[88:91];v=r[86];timer=r[32];r=step([3,2,0],True);check('RESET priority during collapse and preserved best',r[0]==1 and r[86]==v and r[1]==3 and r[88:91]==best,[timer,r[0],r[86]])
else:check('natural collapse for RESET interrupt',False)
c.close();raw.close();tmp.unlink(missing_ok=True);(out/'inputs.u16le').write_bytes(inputs)
with wave.open(str(out/'tia_audio.wav'),'rb') as w:pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2');peak=int(np.abs(pcm.astype(np.int32)).max());clip=int((np.abs(pcm.astype(np.int32))>=32767).sum());silence=np.count_nonzero(pcm[(start+120)*1048:(start+3590)*1048])
res=dict(info=c.info,callbacks=f,checks=checks,events=events,raster=dict(hist),traced=trace_count,minsp=minsp,reserve=reserve,hotspot_access_hist=dict(bankhist),alias_semantic_reads=alias_reads,alias_writes=alias_writes,tia_audio_writes=dict(audio_regs),audio_peak=peak,audio_clipping=clip,static_gameover_late_nonzero_samples=int(silence));(out/'result.json').write_text(json.dumps(res,indent=2));print('checks',len(checks),'fail',sum(not x['pass_'] for x in checks), 'raster',hist,flush=True)
