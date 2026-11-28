import sys,pathlib,random,json,collections,gzip,struct,hashlib,time,ctypes as C,numpy as np,os
from stella_libretro import Core,mapping_for
root=pathlib.Path(__file__).resolve().parent.parent; rom=root/'SLUICE_PANIC_RC5_E1_NTSC.bin'; assert hashlib.sha256(rom.read_bytes()).hexdigest()=='698711fbbb8f2a0c71fe86464890d3be35cba312e1df4cdff7653a6adb71bec4'
so,out,policy,seed,n=sys.argv[1:]; out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);seed=int(seed);n=int(n); rng=random.Random(seed)
c=Core(so,str(rom),out,0);assert mapping_for(c.desc)['Fire']==0; print(c.info,flush=True)
trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int; dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]); tmp=out/'bus.tmp'; stats=collections.Counter();hist=collections.Counter();levels=collections.defaultdict(collections.Counter);colors=collections.Counter();gaps=collections.Counter();motion=collections.Counter();spacing=collections.Counter();fail=[];last=None;last_f=-2; minsp=255;maxos=maxvb=reserved=traced=active=0;maxlevel=maxscore=peak=0;p=None;lastspawn=None; raw=gzip.open(out/'states.bin.gz','wb',compresslevel=1); events=gzip.open(out/'events.jsonl.gz','wt',compresslevel=1); inputs=bytearray();h=hashlib.sha256();start=time.monotonic();samples=[]
def bcd(r,o):return sum(((x>>4)*10+(x&15))*100**j for j,x in enumerate(r[o:o+3]))
def err(f,t,v):
 stats['fail_'+t]+=1
 if len(fail)<100:fail.append([f,t,v])
def expected(p,gate):
 lv=p[5]; li=p[1]; rem=p[6];dirty=p[7];score=bcd(p,8);ph=(p[70]+1)&255;base=p[69];lanes=p[2];arr=[]
 for j in range(lanes):
  k=p[11+j];step=base
  if k not in (1,2,7):continue
  if 4<=lv<7:step+=ph&1
  elif lv>=9:step+=int(ph%2==0) if lv>=13 and ph&32 else int(ph%4==0)
  if p[15+j]+step<112:continue
  op=bool(gate&(1<<j));arr.append([j,k,int(op)])
  if k==7:
   if op:score=min(999999,score+250)
   continue
  ok=op==(k==1)
  if ok:score=min(999999,score+(100 if k==1 else 25))
  else:li-=1;dirty|=1
  rem-=1
  if rem==0:
   rem=8
   if not dirty&1:
    score=min(999999,score+500)
    if lv%4==0:li=min(3,li+1)
   dirty=0;lv=min(255,lv+1)
   if lanes==4 and lv>=7:base=2
  if not ok:break
 return (score,li,rem,lv),arr

def save(done):
 result=dict(info=c.info,policy=policy,seed=seed,requested_active=n,complete=done,frames=f+1,active=active,stats=dict(stats),maxlevel=maxlevel,maxscore=maxscore,peak=peak,raster=dict(hist),traced=traced,minsp=minsp,reserved=reserved,maxos=maxos,maxvb=maxvb,levelstats={str(k):dict(v) for k,v in levels.items()},colors=dict(colors),gaps=dict(gaps),motion=dict(motion),spawn_spacing_frames=dict(spacing),failures=fail,state_input_sha256=h.hexdigest(),elapsed=round(time.monotonic()-start,1),callback_counts=c.counters,samples=samples)
 (out/'result.tmp').write_text(json.dumps(result,indent=2));(out/'result.tmp').rename(out/'result.json')
for f in range(n*5+5000):
 keys=set()
 if f==5 and policy in ('expert','reactive','chaos','held'):keys={2}
 elif f==8:keys={0}
 elif p and f>8:
  if policy=='chaos':
   if f%911==0:keys={0,2,3}
   elif f%487==0:keys={3}
   elif f%127==0:keys={2}
   elif f%7<4:keys={k for k in (0,4,5,6,7) if rng.random()<.22}
   if p[0]!=1 and not p[32] and f%17==0:keys.add(0)
  elif policy=='held':
   a=f%1200;keys={0,2} if a<300 else {4,0} if a<600 else {5,0,2} if a<900 else {3,2,0} if a<925 else {4,5} if a<1100 else set()
  elif p[0]!=1:
   if not p[25] and not (p[0]==2 and p[32]):keys={0}
  elif f%{'classic':2,'expert':2,'reactive':12,'novice':18,'idle':10000000}.get(policy,6)==0:
   cand=[(p[15+j],j) for j in range(p[2]) if p[11+j] in (1,2) and bool(p[4]&(1<<j))!=(p[11+j]==1)]
   if not cand:cand=[(p[15+j],j) for j in range(p[2]) if p[11+j]==7 and not p[4]&(1<<j)]
   if policy=='novice' and rng.random()<.3:keys={rng.choice([0,4,5])}
   elif cand:
    _,j=max(cand);keys={0 if j==p[3] else 4 if j<p[3] else 5}
 mask=sum(1<<k for k in keys); sample=f<24 or f%2048<4 or (p and p[0]==2 and p[32] in (1,2,95,96)) or (p and p[0]==1 and p[6]==1 and any(p[11+j] in (1,2,7) and p[15+j]>=109 for j in range(p[2])))
 if sample:assert trace(os.fsencode(tmp))==0
 c.run(keys,f);r=c.memory();assert len(r)==128
 if sample:
  assert trace(None)==0;z=np.fromfile(tmp,dtype=dt);traced+=1;a=z['addr']&0x1fff;w=z['w']==1;vs=z[w&((a&0x1280)==0)&((a&63)==0)&((z['val']&2)!=0)]['cy'];iv=[]
  if f!=last_f+1:last=None
  for v in vs:
   v=int(v)
   if last is not None and v>last:
    d=v-last;hist[d]+=1;iv.append(d)
    if f>2 and d!=19912:err(f,'raster',d);(out/f'bad_{f}.bus.gz').write_bytes(gzip.compress(tmp.read_bytes()));c.snapshot(f)
   last=v
  last_f=f
  if f>3:minsp=min(minsp,int(z['sp'].min()));reserved+=int((w&(a>=0xdb)&(a<=0xe7)).sum())
  timers=z[w&(a==0x296)];poll=z[(~w)&(a==0x284)];ov=[];vb=[]
  for t in timers:
   q=poll[poll['cy']>t['cy']]
   if len(q):(ov if t['val']==35 else vb).append(int(q[0]['cy'])-int(t['cy']))
  maxos=max([maxos]+ov);maxvb=max([maxvb]+vb)
  if f<24 or f%2048==0:samples.append([f,iv,ov,vb,int(z['sp'].min()),len(z)])
  if f==10 or (ov and max(ov)>2150):(out/f'bus_{f}.gz').write_bytes(gzip.compress(tmp.read_bytes()))
 rec=struct.pack('<H',mask)+r;raw.write(rec);inputs.extend(rec[:2]);h.update(rec);mode,li,lanes,kpr,gate,lv,rem,dirty=r[:8];score=bcd(r,8);best=bcd(r,88);maxlevel=max(lv,maxlevel);maxscore=max(score,maxscore)
 if f>2 and not(mode in (0,1,2) and li<=3 and 0<=kpr<lanes<=4 and 1<=lv<=255 and 1<=rem<=8 and score<=best<=999999 and all(x>>4<=9 and x&15<=9 for x in r[8:11]+r[88:91]) and all(k<=8 for k in r[11:15]) and sum(k in (7,8) for k in r[11:15])<=1 and not dirty&126):err(f,'state',r[:91].hex())
 if mode==1:
  active+=1;levels[lv]['active']+=1;levels[lv]['objects_sum']+=sum(k in (1,2,7) for k in r[11:15]);peak=max(peak,sum(k!=0 for k in r[11:15]))
 if p:
  fresh_reset=3 in keys and not p[28];fresh_select=2 in keys and not p[87] and p[0]!=1 and 3 not in keys
  if bcd(p,88)>best:err(f,'best_decrease',[bcd(p,88),best])
  if p[0]!=1 and mode==1:stats['starts']+=1;lastspawn=None
  if fresh_reset:stats['reset_edges']+=1;lastspawn=None
  if p[0]==1 and mode==2:stats['gameovers']+=1
  if mode==2:stats['collapse' if r[32] else 'static_gameover']+=1
  if p[0]==1 and not fresh_reset:
   if p[24]!=5:
    want,arr=expected(p,gate);stats['semantic_updates']+=1
    if (score,li,rem,lv)!=want:err(f,'outcome',[p[:40].hex(),r[:40].hex(),want,arr,mask])
    if arr:
     stats['judge_'+str(len(arr))]+=1
     for j,k,op in arr:stats[f'outcome_{k}_{op}']+=1;levels[p[5]][f'outcome_{k}_{op}']+=1
     if len(arr)>1 or li<p[1] or lv!=p[5] or any(k==7 for j,k,op in arr):events.write(json.dumps([f,'judge',arr,p[:40].hex(),r[:40].hex()])+'\n')
   if li<p[1]:stats['losses']+=1;levels[p[5]]['losses']+=1
   if li>p[1]:stats['extra_lives']+=1
   if lv!=p[5] or rem>p[6]:stats['rounds']+=1;levels[p[5]]['rounds']+=1
   if mode==1:
    for j in range(lanes):
     k=r[11+j];pk=p[11+j]
     if pk==0 and k in (1,2,7) and r[15+j]==8:
      stats[f'spawn_{k}']+=1;levels[lv][f'spawn_{k}']+=1;gaps[r[73]]+=1
      if lastspawn is not None:spacing[f-lastspawn]+=1
      lastspawn=f
      if k==1:colors[r[19+j]]+=1
      if k==7:
       if lv<4:err(f,'early_bonus',lv)
       events.write(json.dumps([f,'bonus_spawn',j,p[:40].hex(),r[:40].hex()])+'\n')
     if k==pk and k in (1,2,7) and r[15+j]>p[15+j]:motion[r[15+j]-p[15+j]]+=1
     if k==pk==1 and r[19+j]!=p[19+j]:err(f,'color_changed',[j,p[19+j],r[19+j]])
  if p[0]==2 and p[32]>1 and not fresh_reset and not fresh_select and mode!=2:err(f,'collapse_skip',[p[32],mask,mode])
  if mode==2 and p[0]==2 and not fresh_reset and not fresh_select and score!=bcd(p,8):err(f,'final_score_changed',[bcd(p,8),score])
  if mode==1 and p[0]==1 and gate!=p[4] and not fresh_reset:stats['gate_changes']+=1;levels[lv]['gate_changes']+=1
 if f in (0,8,1000) or f%20000==0:c.snapshot(f)
 p=r
 if f%5000==0:raw.flush();events.flush();save(False);print(policy,f,active,maxlevel,len(fail),flush=True)
 if active>=n:break
raw.close();events.close();(out/'inputs.u16le').write_bytes(inputs);tmp.unlink(missing_ok=True);save(True);c.close();print('DONE',policy,f+1,active,len(fail),flush=True)
