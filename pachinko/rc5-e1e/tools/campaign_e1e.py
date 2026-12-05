"""E1E new controller-only stress. RAM is observed, never written. Pixel decisions use prior pixels only."""
import argparse, pathlib, hashlib, random, json, collections, gzip, struct, time, ctypes as C, os, subprocess, wave
import numpy as np
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent.parent
SHA={'E1E':'8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b','E1D':'37254135026e805cc74bf8e66bfb513312f929e23054eb8e00e55a7ba62c4a28'}
profiles={'beginner':(18,.30),'casual':(10,.10),'experienced':(4,.01),'expert':(2,0),'perfectionist':(2,0),'score_hunter':(2,0),'risk_taker':(2,0),'panicker':(3,.65),'chaotic':(1,1),'exploiter':(2,0),'saboteur':(1,1),'distracted':(6,.05),'pixel_fast':(4,0),'pixel_slow':(12,0),'video':(4,0),'idle':(1,0)}
a=argparse.ArgumentParser();a.add_argument('profile',choices=profiles);a.add_argument('variant',type=int);a.add_argument('seed',type=int);a.add_argument('target',type=int);a.add_argument('out');a.add_argument('--rom',choices=SHA,default='E1E');a.add_argument('--replay');a.add_argument('--video',action='store_true');a.add_argument('--limit',type=int);args=a.parse_args();out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True);rom=root/(args.rom+'.bin');assert hashlib.sha256(rom.read_bytes()).hexdigest()==SHA[args.rom];so=root/'reference/health/cores/stella_closure.so';c=Core(str(so),str(rom),out,args.target*8+10000 if args.video or args.replay else 0);print('START',args.profile,c.info,flush=True)
rng=random.Random(args.seed);cad,noise=profiles[args.profile];stats=collections.Counter();levelstats=collections.defaultdict(collections.Counter);hist=collections.Counter();alerts=[];inputhash=hashlib.sha256();statehash=hashlib.sha256();pixhash=hashlib.sha256();raw=gzip.open(out/'states.bin.gz','wb',compresslevel=1);inp=open(out/'inputs.u16le','wb');p=None;img=None;last=None;lastf=-2;maxlevel=maxscore=active=0;continuous=bestcontinuous=0;minsp=255;removed=reserved=trace_count=0;start=time.monotonic();vid=None;firstcap=None;first255=None;trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int;tmp=out/'trace.tmp';dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);eventlog=[];replay=pathlib.Path(args.replay).read_bytes() if args.replay else None;birth=[None]*4;lastjudge=None;reaction=collections.Counter();spacing=collections.Counter();seen_colors=set();pixels=[]
# Palette is derived from earlier actual screenshots, not hidden runtime state.
pal=json.loads((root/'raw/visual/pixels.json').read_text());colors=np.array(sorted({tuple(v[0]) for r in pal if r['kind'] in (1,7) and r['pos']==60 for v in r['colors']}),dtype=np.uint8)
def observe(im):
 if im is None or im.shape[:2]!=(228,160):return [],[],[]
 keep=[];gates=[];objects=[];water=0
 for j in range(4):
  a=im[48+40*j:70+40*j];ref=np.median(a[:,126:130],axis=1).astype(np.uint8);white=(a[:,135:147].min(2)>215)&((a[:,135:147].max(2)-a[:,135:147].min(2))<8)
  if white.sum()>12:keep.append(j)
  gates.append(np.count_nonzero(np.any(a[:,120:124]!=ref[:,None,:],axis=2))>55)
  if np.median(ref.max(1)-ref.min(1))<12:continue
  water+=1;b=a[:,4:119];eq=np.zeros(b.shape[:2],bool)
  for col in colors:eq|=np.all(b==col,axis=2)
  diff=np.any(b!=ref[:,None,:],axis=2);eq&=diff;black=np.all(b==0,axis=2)&diff
  if black.sum()>=12:objects.append((int(np.where(black)[1].max())+4,j,False))
  elif eq.sum()>=12:objects.append((int(np.where(eq)[1].max())+4,j,True))
 return (keep,gates,objects) if water else ([],[],[])
def bcd(r,o):return sum(((x>>4)*10+(x&15))*100**j for j,x in enumerate(r[o:o+3]))
def movement(lv,ph,base,v):
 if not v:return base+int(ph%8<[0,0,0,0,0,2,2,4,4,6,6,0,0,2,2,3][min(lv,15)])
 return base+int((4<=lv<7 and ph%2==1) or (lv>=9 and ((ph%2==0) if lv>=13 and ph&32 else ph%4==0)))
def expected(p,gate):
 lv,li,rem,dirty=p[5],p[1],p[6],p[7];sc=bcd(p,8);ph=(p[70]+1)&255;base=p[69];v=p[86];arr=[]
 for j in range(p[2]):
  k=p[11+j]
  if k not in (1,2,7) or p[15+j]+movement(lv,ph,base,v)<112:continue
  op=bool(gate&(1<<j));arr.append((j,k,op))
  if k==7:
   if op:sc=min(999999,sc+250)
   continue
  ok=op==(k==1)
  if ok:sc=min(999999,sc+(100 if k==1 else 25))
  else:li-=1;dirty|=1
  rem-=1
  if not rem:
   rem=8
   if not dirty&1:
    sc=min(999999,sc+500)
    if lv%4==0:li=min(3,li+1)
   dirty=0;lv=min(255,lv+1)
   if p[2]==4 and lv>=(7 if v else 11):base=2
  if not ok:break
 return (sc,li,rem,lv),arr
def alert(f,k,d):
 stats['alert_'+k]+=1
 if len(alerts)<100:alerts.append([f,k,d])
def save(done):
 r=dict(profile=args.profile,variant=args.variant,seed=args.seed,target=args.target,complete=done,rom=c.info,frames=f+1,active=active,continuous_max=bestcontinuous,maxlevel=maxlevel,maxscore=maxscore,first_cap=firstcap,first255=first255,stats=dict(stats),levelstats={str(k):dict(v) for k,v in levelstats.items()},raster=dict(hist),trace_callbacks=trace_count,min_sp=minsp,removed_accesses=removed,reserved_writes=reserved,alerts=alerts,input_sha256=inputhash.hexdigest(),state_sha256=statehash.hexdigest(),pixel_stream_sha256=pixhash.hexdigest(),reaction_frames=dict(reaction),judgement_spacing=dict(spacing),colors=sorted(seen_colors),elapsed=round(time.monotonic()-start,2),events=eventlog[:500],callback_counts=c.counters)
 (out/'result.tmp').write_text(json.dumps(r,indent=2));(out/'result.tmp').replace(out/'result.json')
for f in range(args.limit or (len(replay)//2 if replay is not None else args.target*5+5000)):
 keys=set();pol=args.profile;visual=pol.startswith('pixel');obs=None
 if replay is not None:keys={k for k in range(16) if int.from_bytes(replay[2*f:2*f+2],'little')&(1<<k)}
 elif f==5 and args.variant:keys={2}
 elif f==8:keys={0}
 elif f>8:
  if visual:
   if f%cad==0:
    obs=observe(img);keep,gate,obj=obs
    if not keep:keys={0}
    elif len(keep)==1:
     q=[(x,j) for x,j,w in obj if bool(not gate[j])!=w]
     if q:
      _,j=max(q);keys={0 if j==keep[0] else 4 if j<keep[0] else 5}
  elif pol=='chaotic':
   if f%487==0:keys={3}
   elif f%127==0:keys={2}
   else:keys={k for k in (0,4,5,6,7) if rng.random()<.22}
   if p[0]!=1 and not p[32] and f%17==0:keys.add(0)
  elif pol=='saboteur':
   t=f%1200;keys={0,2} if t<250 else {4,0} if t<450 else {5,0,2} if t<650 else {3,2,0} if t<675 else {4,5} if t<850 else ({0} if f%2 else {4,5}) if t<1000 else set()
  elif p[0]!=1:
   if not p[25] and not(p[0]==2 and p[32]):keys={0}
  elif pol=='exploiter' and f%1739==0:keys={0,2,3}
  elif pol=='idle' or pol=='distracted' and f%3000>=2100:pass
  elif f%cad==0:
   q=[(p[15+j],j) for j in range(p[2]) if p[11+j] in (1,2) and bool(p[4]&(1<<j))!=(p[11+j]==1)]
   bonus=[(p[15+j],j) for j in range(p[2]) if p[11+j]==7 and not p[4]&(1<<j)]
   if pol=='score_hunter' and bonus and (not q or max(q)[0]<90):q=bonus
   if not q and pol!='perfectionist':q=bonus
   if pol=='risk_taker':q=[x for x in q if x[0]>=100]
   if noise and rng.random()<noise:keys={rng.choice([0,4,5])}
   elif q:
    _,j=max(q);keys={0 if j==p[3] else 4 if j<p[3] else 5}
 sample=f<12 or f%4096<3 or (p and p[0]==2 and p[32] in (1,2,95,96))
 if sample:assert trace(os.fsencode(tmp))==0
 c.run(keys,f);r=c.memory();assert len(r)==128
 if sample:
  assert trace(None)==0;z=np.fromfile(tmp,dtype=dt);trace_count+=1;ad=z['addr']&0x1fff;wr=z['w']==1;vs=z[wr&((ad&0x1280)==0)&((ad&63)==0)&((z['val']&2)!=0)]['cy'];
  if f!=lastf+1:last=None
  for v in vs:
   v=int(v)
   if last is not None and v>last:
    n=v-last;hist[n]+=1
    if f>2 and n!=19912:alert(f,'raster',n)
   last=v
  lastf=f
  if f>3:
   minsp=min(minsp,int(z['sp'].min()));reserved+=int((wr&(ad>=0xdb)&(ad<=0xe7)).sum())
  for bank,rs in {1:[(0x152a,0x1545),(0x155e,0x1565),(0x1950,0x1982)],2:[(0x12bf,0x12e7)],3:[(0x1000,0x1185)]}.items():
   for lo,hi in rs:removed+=int(((z['bank']==bank)&(ad>=lo)&(ad<hi)).sum())
  if f==10 or stats['alert_raster'] and f%4096<3:(out/f'bus_{f}.gz').write_bytes(gzip.compress(tmp.read_bytes()))
 mask=sum(1<<k for k in keys);rec=struct.pack('<H',mask)+r;raw.write(rec);inp.write(rec[:2]);inputhash.update(rec[:2]);statehash.update(r[:91]);
 if args.video or args.replay or f%120==0:pixhash.update(hashlib.sha256(c.pixels or b'').digest())
 mode,li,lanes,kpr,gate,lv,rem,dirty=r[:8];sc=bcd(r,8);best=bcd(r,88);maxlevel=max(maxlevel,lv);maxscore=max(maxscore,sc)
 stats['mode_'+str(mode)]+=1
 if mode==1:
  active+=1;continuous+=1;bestcontinuous=max(continuous,bestcontinuous);levelstats[lv]['active']+=1;stats['peak_objects']=max(stats['peak_objects'],sum(k in (1,2,7) for k in r[11:15]))
 else:continuous=0
 if sc==999999 and firstcap is None:firstcap=f
 if lv==255 and first255 is None:first255=f
 if f>2 and not(mode in (0,1,2) and li<=3 and 0<=kpr<lanes<=4 and 1<=lv<=255 and 1<=rem<=8 and sc<=best<=999999 and all(x>>4<=9 and x&15<=9 for x in r[8:11]+r[88:91]) and all(k<=8 for k in r[11:15]) and sum(k in (7,8) for k in r[11:15])<=1 and not dirty&126):alert(f,'state',r[:91].hex())
 if p:
  reset=3 in keys and not p[28]
  if bcd(p,88)>best:alert(f,'record_decrease',[bcd(p,88),best])
  if p[0]!=1 and mode==1:stats['starts']+=1;birth=[None]*4;lastjudge=None
  if reset and mode==1 and li==3 and sc==0:stats['reset_initialized']+=1;birth=[None]*4;lastjudge=None;continuous=1
  if p[0]==1 and mode==2:stats['gameovers']+=1;eventlog.append([f,'gameover',sc])
  if p[0]==2 and p[32] and mode==2 and r[32]==0:stats['collapse_finished']+=1
  if p[0]==1 and not reset:
   if p[24]!=5:
    want,arr=expected(p,gate);stats['semantic_updates']+=1
    if (sc,li,rem,lv)!=want:alert(f,'outcome',[p[:40].hex(),r[:40].hex(),want,arr,mask])
    for j,k,op in arr:
     stats[f'judge_{k}_{int(op)}']+=1;levelstats[p[5]][f'judge_{k}_{int(op)}']+=1
     if birth[j] is not None:reaction[f-birth[j]]+=1;birth[j]=None
     if k!=7:
      if lastjudge is not None:spacing[f-lastjudge]+=1
      lastjudge=f
   if li<p[1]:stats['losses']+=1;birth=[None]*4;lastjudge=None;eventlog.append([f,'loss',p[1],li,p[72],list(p[11:15]),list(p[15:19]),gate]);
   if li>p[1]:stats['extra_lives']+=1
   if rem>p[6] or lv!=p[5]:stats['rounds']+=1
   if gate!=p[4]:stats['gate_changes']+=1
   if kpr!=p[3]:stats['keeper_moves']+=1
   if mode==1:
    for j in range(lanes):
     k=r[11+j];pk=p[11+j]
     if pk==0 and k in (1,2,7) and r[15+j]==8:stats[f'spawn_{k}']+=1;levelstats[lv][f'spawn_{k}']+=1;birth[j]=f
     if k==1:seen_colors.add(r[19+j])
     if pk==k==1 and p[19+j]!=r[19+j]:alert(f,'fish_color',[j,p[19+j],r[19+j]])
 if obs is not None and p and p[0]==1:
  keep,gs,objs=obs;stats['visual_samples']+=1;stats['keeper_correct']+=int(keep==[p[3]])
  if len(gs)==4:stats['gate_compared']+=p[2];stats['gate_correct']+=sum(bool(not gs[j])==bool(p[4]&(1<<j)) for j in range(p[2]))
 if visual and c.pixels:img=np.frombuffer(c.pixels,dtype=np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3][:,:,::-1].copy()
 if f in (0,8,1000) or f%12000==0:c.snapshot(f)
 if args.video and c.pixels:
  if vid is None:vid=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-threads','1','-f','rawvideo','-pix_fmt','bgr0','-s',f'{c.width}x{c.height}','-r','60','-i','-','-an','-c:v','libx264','-threads','1','-preset','ultrafast','-crf','18','-pix_fmt','yuv420p',str(out/'silent.mp4')],stdin=subprocess.PIPE)
  vid.stdin.write(c.pixels if c.pitch==c.width*4 else b''.join(c.pixels[y*c.pitch:y*c.pitch+c.width*4] for y in range(c.height)))
 p=r
 if f%5000==0:raw.flush();inp.flush();save(False);print(args.profile,f,active,maxlevel,len(alerts),flush=True)
 if replay is None and active>=args.target:break
raw.close();inp.close();c.close();tmp.unlink(missing_ok=True)
if vid:
 vid.stdin.close();assert vid.wait()==0;subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(out/'silent.mp4'),'-i',str(out/'tia_audio.wav'),'-c:v','copy','-c:a','aac',str(out/'gameplay.mp4')],check=True);(out/'silent.mp4').unlink()
save(replay is not None or active>=args.target);print('DONE',args.profile,f+1,active,len(alerts),flush=True)
