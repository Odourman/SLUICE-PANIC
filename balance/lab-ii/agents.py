"""Natural controller-only trials; deterministic matched title timing/agent RNG.
Pixel agent's decision consumes only rendered pixels, not RAM. RAM used for metrics only.
"""
import collections, gzip, hashlib, json, pathlib, sys, random, struct, os, ctypes as C, subprocess
import numpy as np
from fairness_v2 import ROOT,LAB
sys.path.insert(0,str(LAB/'pach/tools'));from stella_libretro import Core
OUT=ROOT/'checkpoint'; SO=LAB/'health/cores/stella_closure.so'
PROFILES={ # lag,cadence,error prob,combined,bonus priority,distraction chance
 'precision':(4,4,0,True,True,0), 'typical':(12,8,.025,True,False,0), 'novice':(18,14,.065,False,False,0),
 'slow':(24,16,.035,False,False,0),'risk':(10,8,.04,True,True,0),'distracted':(12,8,.025,True,False,.055),
 'stress':(16,10,.08,True,False,.035),'pixel':(12,8,0,True,False,0)}
ROM={'E1E':LAB/'native_base/FISH_SLUICE_RC5_E1E_NTSC.bin','FLOW_OPT':LAB/'FLOW_OPT/FLOW_OPT.bin'}
ROM.update({x:OUT/'variants'/x/(x+'.bin') for x in ('CLASSIC_ONRAMP','EXPERT_SPEED','EXPERT_GAP','LATE_RAMP')})
def pixel_read(c):
 if not c.pixels:return (0,0,0,[])
 # Sample row-local background from x=9..119 by matching the usual water row at x=12 and x=116;
 # identify foreground through a majority of water-colored pixels, and black bomb silhouette.
 p=np.frombuffer(c.pixels,np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3]
 lanes=0;gates=0;keepers=[];obj=[]
 for j in range(4):
  y=46+j*40; a=p[y:y+27,8:116];bg=p[y:y+27,35:105:7];b=bg.astype(np.int16)
  # Median across water row; inactive lane is neutral grey. Most of the lane is background.
  row=np.median(b,axis=1).astype(np.uint8)
  if np.mean(np.max(row,axis=1).astype(int)-np.min(row,axis=1).astype(int))<25:continue
  lanes=j+1; gate=p[y+4:y+23,120:124]; gbg=row[4:23,None,:];open_=np.mean(np.all(gate==gbg,axis=2))>.45
  if open_:gates|=1<<j
  k=p[y:y+27,134:149];keepers.append((int(np.count_nonzero(np.all(k>=220,axis=2))),j))
  diff=np.any(a!=row[:,None,:],axis=2)
  # Sprite begins at pos; require enough vertically grouped pixels; reject tiny fragments and right-side hits.
  cols=np.where(diff.sum(axis=0)>=3)[0];
  if len(cols)<2 or len(cols)>18:continue
  x=int(cols.min())+8;sub=a[:,cols.min():cols.max()+1];black=int(np.count_nonzero(np.all(sub==0,axis=2)))
  # All colored fish/bonus require an open gate. Ignore impact fragments by position/shape.
  if x>=108:continue
  if black>=10:kind=2
  elif diff.sum()>=80:kind=1;x+=8
  else:continue
  if x<112:obj.append((j,kind,x))
 k=max(keepers,default=(0,0));return (lanes,k[1],gates,obj) if k[0]>=15 else (0,0,0,[])
def ram_read(r):return (r[2],r[3],r[4],[(j,r[11+j],r[15+j]) for j in range(r[2]) if r[11+j] in (1,2,7)])
def select_action(now,old,lag,combined,bonus,profile,rng):
 lanes,k,g,_=now; ol,ok,og,obs=old
 if not lanes:return 0
 # Only lagged observations of objects are used. Current gate/keeper are own-control feedback.
 # Predict the position conservatively; stale observations at the gate are ignored.
 tasks=[]
 for j,kind,x in obs:
  if j>=lanes or (kind==7 and not bonus) or x>=112:continue
  if bool(g&(1<<j))==(kind!=2):continue
  tasks.append((x+(6 if kind!=7 else -20),j,kind))
 tasks.sort(reverse=True)
 if not tasks:return 0
 _,j,kind=tasks[0]
 if j!=k:return 16 if j<k else 32
 if not combined:return 1
 if len(tasks)>1:
  j2=tasks[1][1];return 1|(16 if j2<k else 32 if j2>k else 0)
 return 1

def run(v,mode,profile,seed,n,video=False):
 out=OUT/'agents'/f'{v}_{mode}_{profile}_{seed}';out.mkdir(parents=True,exist_ok=True)
 c=Core(str(SO),str(ROM[v]),out,n if video else 0);assert c.info['core_sha256']=='33010108ad251e51ccea94089bfa5d94753acc6453f92db8b5e9c8126cf15fdd'
 lag,cad,noise,combined,bonus,distraction=PROFILES[profile];rng=random.Random(seed);start=32+(seed%117);hist=collections.deque(maxlen=lag+1);prev=None;active=0;firstloss=None;lost=0;extras=0;judged=0;actions=0;comb=0;movement=0;toggles=0;gameover=False;sumobjects=0;maxlevel=0;score=0;stages=collections.defaultdict(collections.Counter);gaps=[];lastjudge=None;birth=[None]*4;travel=[];missed=0;pause=0;buf=bytearray();raster=collections.Counter();sp=255;reserved=0;lastvs=None;lastsample=None;maxos=0;maxvb=0;violations=[]
 trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int;tmp=out/'trace.tmp';dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);vid=None
 for f in range(n):
  mask=0
  if f==4 and mode:mask=4
  elif f==start:mask=1
  elif f>start and f%cad==0 and hist:
   # Pixel branch never checks RAM for decisions; both branches end at first game-over for metrics.
   now=hist[-1];old=hist[0]
   if len(hist)==lag+1:
    if pause>0:pause-=1
    elif rng.random()<distraction:pause=rng.randint(1,3)
    elif rng.random()<noise:mask=rng.choice([1,16,32,0])
    else:mask=select_action(now,old,lag,combined,bonus,profile,rng)
  sample=f<8 or f%521<3
  if sample:assert trace(os.fsencode(tmp))==0
  c.run({i for i in range(16) if mask&(1<<i)},f);r=c.memory()
  if sample:
   assert trace(None)==0;z=np.fromfile(tmp,dtype=dt);a=z['addr']&0x1fff;w=z['w']==1;vs=z[w&((a&0x1280)==0)&((a&63)==0)&((z['val']&2)!=0)]['cy'];
   if lastsample!=f-1:lastvs=None
   for vv in vs:
    vv=int(vv)
    if lastvs is not None and vv>lastvs:raster[vv-lastvs]+=1
    lastvs=vv
   lastsample=f
   if f>3:sp=min(sp,int(z['sp'].min()));reserved+=int((w&(a>=0xdb)&(a<=0xe7)).sum())
   timers=z[w&(a==0x296)];poll=z[(~w)&(a==0x284)]
   for t in timers:
    q=poll[poll['cy']>t['cy']]
    if len(q):
     n0=int(q[0]['cy'])-int(t['cy'])
     if int(t['val'])==35:maxos=max(maxos,n0)
     elif int(t['val'])==43:maxvb=max(maxvb,n0)
  if profile=='pixel':
   # Read pixels only; sampling at every frame to supply exact perception lag.
   hist.append(pixel_read(c))
  else:hist.append(ram_read(r) if r[0]==1 else (0,0,0,[]))
  buf.extend(struct.pack('<H',mask)+r)
  if r[0]==1:
   active+=1; maxlevel=max(maxlevel,r[5]);score=sum(((x>>4)*10+(x&15))*100**i for i,x in enumerate(r[8:11]));ns=sum(k in (1,2,7) for k in r[11:15]);sumobjects+=ns;st=stages[str(r[5])];st['active']+=1;st['objects']+=ns
   if not (0<=r[3]<r[2]<=4 and r[1]<=3 and 1<=r[5]<=255 and 1<=r[6]<=8):violations.append(['invariant',f])
  if prev and prev[0]==1:
   if r[1]<prev[1]:
    lost+=prev[1]-r[1];firstloss=firstloss if firstloss is not None else active;stages[str(prev[5])]['lost']+=1;birth=[None]*4;lastjudge=None
   if r[1]>prev[1]:extras+=r[1]-prev[1]
   n0=(prev[6]-r[6])%8
   if n0:judged+=n0;stages[str(prev[5])]['judged']+=n0;gaps.extend([f-lastjudge] if lastjudge is not None else []);lastjudge=f
   actions+=bool(mask);comb+=bool(mask&1 and mask&48);movement+=prev[3]!=r[3];toggles+=prev[4]!=r[4];stages[str(prev[5])]['actions']+=bool(mask)
   for j in range(4):
    if prev[11+j]==0 and r[11+j] in (1,2):birth[j]=f
    if prev[11+j] in (1,2) and r[11+j] in (3,4) and birth[j] is not None:travel.append(f-birth[j]);birth[j]=None
   if r[0]==2:gameover=True
  if video and c.pixels:
   if vid is None:vid=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr0','-s',f'{c.width}x{c.height}','-r','60','-i','-','-vf','scale=640:480:flags=neighbor','-an','-c:v','libx264','-threads','1','-preset','ultrafast','-crf','20','-pix_fmt','yuv420p',str(out/'silent.mp4')],stdin=subprocess.PIPE)
   vid.stdin.write(b''.join(c.pixels[y*c.pitch:y*c.pitch+c.width*4] for y in range(c.height)))
  prev=r
  if gameover:break
 c.close();tmp.unlink(missing_ok=True)
 if vid:
  vid.stdin.close();assert vid.wait()==0;subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(out/'silent.mp4'),'-i',str(out/'tia_audio.wav'),'-c:v','copy','-c:a','aac','-shortest',str(out/'gameplay.mp4')],check=True);(out/'silent.mp4').unlink()
 (out/'states.bin.gz').write_bytes(gzip.compress(buf,compresslevel=1));res=dict(variant=v,mode=mode,profile=profile,seed=seed,frames=f+1,active=active,level=maxlevel,score=score,losses=lost,first_loss=firstloss,gameover=gameover,extra_lives=extras,judgments=judged,actions=actions,combined=comb,moves=movement,toggles=toggles,mean_objects=sumobjects/max(1,active),travel_min=min(travel,default=None),travel_median=float(np.median(travel)) if travel else None,judgment_gap_min=min(gaps,default=None),raster=dict(raster),min_sp=sp,reserved=reserved,max_os=maxos,max_vb=maxvb,violations=violations,rom_sha=c.info['rom_sha256'],stages=stages)
 (out/'result.json').write_text(json.dumps(res,indent=2));assert not violations and reserved==0 and set(raster)<= {19905,19912};return {k:res[k] for k in ('variant','mode','profile','seed','active','level','score','losses','gameover','actions','combined','max_os')}
if __name__=='__main__':
 print(run(sys.argv[1],int(sys.argv[2]),sys.argv[3],int(sys.argv[4]),int(sys.argv[5]),'--video' in sys.argv))
