"""Controller agent decisions use actual previous pixels and its own clock only. RAM is a separate measurement observer."""
import pathlib,sys,random,hashlib,json,gzip,collections,struct,numpy as np
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent.parent;out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);cadence=int(sys.argv[3]);seed=int(sys.argv[4]);n=int(sys.argv[5]);rng=random.Random(seed);c=Core(sys.argv[1],str(root/'SLUICE_PANIC_RC5_E1_NTSC.bin'),out,0);assert c.info['rom_sha256']=='698711fbbb8f2a0c71fe86464890d3be35cba312e1df4cdff7653a6adb71bec4';pal=json.loads((root/'raw/visual/pixels.json').read_text());fish={tuple(v[0]) for r in pal if r['kind'] in [1,7] and r['pos']==60 for v in r['colors']};colors=np.array(sorted(fish),dtype=np.uint8);stats=collections.Counter();raw=gzip.open(out/'states.bin.gz','wb',compresslevel=1);inputs=bytearray();p=None;maxlevel=maxscore=0;select_at=rng.randrange(5,35);start_at=select_at+4;pred=[];errors=collections.Counter(); last_press=set(); img=None

def observe_image(img):
 # Native emulator viewport: 160 color clocks wide. Compare object rows to row background.
 keeper=[];gates=[];objs=[]; water_lanes=0
 if img is None or img.shape[:2]!=(228,160):return keeper,gates,objs
 for j in range(4):
  a=img[48+40*j:70+40*j];bg=a[:,20:100,:];rows=np.array([np.bincount((r[:,0].astype(np.int32)<<16)|(r[:,1].astype(np.int32)<<8)|r[:,2],minlength=1).argmax() for r in bg],dtype=np.int32) if False else None
  # Water/background sampled at x125, outside moving objects before gate. Detect keeper independently.
  b=a[:,126:130];ref=np.median(b,axis=1).astype(np.uint8);white=(a[:,135:147].min(2)>215)&((a[:,135:147].max(2)-a[:,135:147].min(2))<8)
  if white.sum()>12:keeper.append(j)
  gate_pix=a[:,120:124];closed=int(np.count_nonzero(np.any(gate_pix!=ref[:,None,:],axis=2))>55);gates.append(closed)
  if np.median(ref.max(1)-ref.min(1))<12:continue
  water_lanes+=1
  # Use learned exact palette values (actual forced screenshot pixels), not RAM or hidden object identifiers.
  a0=a[:,4:119];eq=np.zeros(a0.shape[:2],bool)
  for col in colors:eq|=np.all(a0==col,axis=2)
  eq &= np.any(a0!=ref[:,None,:],axis=2);black=np.all(a0==0,axis=2)&np.any(a0!=ref[:,None,:],axis=2)
  if black.sum()>=12:
   _,x=np.where(black);objs.append((int(x.max())+4,j,0))
  elif eq.sum()>=12:
   _,x=np.where(eq);objs.append((int(x.max())+4,j,1))
 return (keeper,gates,objs) if water_lanes else ([],[],[])
for f in range(n):
 keys=set();keeper,gates,objs=observe_image(img) if f%cadence==0 else ([],[],[])
 if f==select_at:keys={2}
 elif f==start_at:keys={0}
 elif f>start_at and f%cadence==0:
  if not keeper:keys={0}
  elif len(keeper)==1:
   cand=[(x,j) for x,j,want in objs if bool(not gates[j])!=bool(want)]
   if cand:
    _,j=max(cand);keys={0 if j==keeper[0] else 4 if j<keeper[0] else 5}
 # No RAM influences keys, even on restart.
 c.run(keys,f);r=c.memory();img=np.frombuffer(c.pixels,dtype=np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3][:,:,::-1].copy();mask=sum(1<<k for k in keys);raw.write(struct.pack('<H',mask)+r);inputs.extend(struct.pack('<H',mask));sc=sum(((x>>4)*10+(x&15))*100**j for j,x in enumerate(r[8:11]));maxscore=max(maxscore,sc);maxlevel=max(maxlevel,r[5]);stats['active']+=r[0]==1
 if p:
  if p[0]!=1 and r[0]==1:stats['starts']+=1
  if p[0]==1 and r[0]==2:stats['gameover']+=1
  if p[0]==1 and r[1]<p[1]:stats['losses']+=1
  if p[0]==1 and r[0]==1 and r[6]>p[6]:stats['rounds']+=1
 # Evaluation of image classification uses preceding observer RAM after decisions have been chosen. Image renders before overscan, so one callback lag expected.
 if p and p[0]==1 and f%cadence==0:
  stats['decision_samples']+=1
  if len(keeper)==1 and keeper[0]==p[3]:stats['keeper_exact']+=1
  if len(gates)==4:stats['gate_match_lane']+=sum(int(bool(not gates[j])==bool(p[4]&(1<<j))) for j in range(p[2]));stats['gate_lanes_compared']+=p[2]
 if f%2500==0:c.snapshot(f)
 p=r
raw.close();(out/'inputs.u16le').write_bytes(inputs);c.close();res=dict(info=c.info,frames=n,cadence=cadence,seed=seed,select_at=select_at,start_at=start_at,stats=dict(stats),maxlevel=maxlevel,maxscore=maxscore,colors=[list(map(int,x)) for x in colors]);(out/'result.json').write_text(json.dumps(res,indent=2));print(res,flush=True)
