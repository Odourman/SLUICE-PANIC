"""Offline, deterministic measurement of natural state/input streams; no synthetic frames."""
import pathlib,sys,json,gzip,collections,struct,hashlib,numpy as np, csv
root=pathlib.Path(__file__).resolve().parent.parent;raw=root/'raw';report={}; all_level=collections.defaultdict(collections.Counter)
for folder in sorted(raw.iterdir()):
 rf=folder/'result.json'; sf=folder/'states.bin.gz'
 if not (rf.exists() and sf.exists()):continue
 r=json.loads(rf.read_text())
 if 'policy' not in r or not r.get('complete'):continue
 data=gzip.decompress(sf.read_bytes());assert len(data)==r['frames']*130;assert hashlib.sha256(data).hexdigest()==r['state_input_sha256'];assert (folder/'inputs.u16le').read_bytes()==b''.join(data[i:i+2] for i in range(0,len(data),130))
 # each state is exact RIOT RAM after controller-only frame. Track naturally observed object lifetimes, score cap, and traffic timing.
 a=np.frombuffer(data,dtype=np.uint8).reshape(-1,130);m=a[:,2:];mask=a[:,0].astype(np.uint16)+256*a[:,1].astype(np.uint16);stats=collections.Counter();reaction=collections.defaultdict(list);spacing=[];mandatory_spacing=[];last_judge=None;last_mandatory=None;birth=[None]*4;pending=[None]*4;round_spawns=0;round_id=0;bonus_alerts=[];near=[];round_cross=[];cap_frame=None;cap_level=None;first255=None;min_react=[];bonus_counts=[];max_unresolved=0;min_pos=128;max_pos=0
 def bcd(x,o):return sum(((int(v)>>4)*10+(int(v)&15))*100**j for j,v in enumerate(x[o:o+3]))
 for i in range(1,len(m)):
  p=m[i-1];q=m[i];mode=int(q[0]);reset=bool(mask[i]&8 and not p[28]);lv=int(q[5]);sc=bcd(q,8);max_unresolved=max(max_unresolved,sum(int(v) in (1,2,7) for v in q[11:15]));
  if sc==999999 and cap_frame is None:cap_frame=i;cap_level=lv
  if lv==255 and first255 is None:first255=i
  if mode!=1 and p[0]!=1:continue
  if reset or p[0]!=1:
   birth=[None]*4;pending=[None]*4;round_spawns=0;round_id+=1;last_judge=last_mandatory=None;continue
  # Logic advances unless pre phase was 5. Existing objects processed in lane order; use recorded post gates.
  if p[24]==5:continue
  level=int(p[5]);remain=int(p[6]);base=int(p[69]);ph=(int(p[70])+1)&255;gates=int(q[4]);lanes=int(p[2]);loss=False;active_bonus=bool(any(int(x) in (7,8) for x in p[11:15]));spawn_flag=bool(p[7]&128)
  for j in range(4):
   if j>=max(lanes,int(q[2])):break
   k=int(p[11+j]);nk=int(q[11+j]);pos=int(p[15+j]);np0=int(q[15+j]);
   if k==0 and nk in (1,2,7) and np0==8:
    birth[j]=i;pending[j]=nk;stats['tracked_spawn_'+str(nk)]+=1
    if nk==7:
     stats['bonus_spawn']+=1
     if spawn_flag:bonus_alerts.append([i,j,'flag already set',round_id])
     spawn_flag=True;round_spawns+=1
     if round_spawns>1:bonus_alerts.append([i,j,'two spawns in one reconstructed round',round_id])
    continue
   if k not in (1,2,7):continue
   step=base
   if 4<=level<7:step+=ph&1
   elif level>=9:step+=int(ph%2==0) if level>=13 and ph&32 else int(ph%4==0)
   if pos+step<112:continue
   stats['judgements']+=1;op=bool(gates&(1<<j));stats[f'judge_{k}_{int(op)}']+=1
   if birth[j] is not None:
    dt=i-birth[j];reaction[k].append(dt)
    if len(min_react)<10000:min_react.append([dt,i,j,k,level])
   birth[j]=None;pending[j]=None
   if last_judge is not None:spacing.append(i-last_judge)
   last_judge=i
   if k==7:continue
   if last_mandatory is not None:mandatory_spacing.append(i-last_mandatory)
   last_mandatory=i;remain-=1
   ok=op==(k==1)
   if remain==0:
    remain=8;round_id+=1;bonus_counts.append(round_spawns);round_spawns=0;spawn_flag=False;level=min(255,level+1)
    if lanes<4:lanes+=1
    elif level>=7:base=2
    if active_bonus and any(int(x) in (7,8) for x in q[11:15]):round_cross.append([i,int(p[5]),int(q[5]),int(p[7]),int(q[7]),list(map(int,q[11:15]))])
   if not ok:
    loss=True;birth=[None]*4;pending=[None]*4;break
  if loss or mode!=1:last_judge=last_mandatory=None
  if int(q[5])>=7 and q[0]==1 and sum(int(k) in (1,2) and int(q[15+j])>=80 for j,k in enumerate(q[11:15]))>=2 and len(near)<2000:
   near.append([i,q.tobytes().hex()])
 def dist(x):
  return dict(n=len(x),min=min(x) if x else None,p01=float(np.quantile(x,.01)) if x else None,median=float(np.median(x)) if x else None,max=max(x) if x else None,hist=dict(collections.Counter(x)))
 report[folder.name]=dict(frames=r['frames'],active=r['active'],source_state_input_sha256=r['state_input_sha256'],reaction_frames={str(k):dist(v) for k,v in reaction.items()},judgement_spacing_frames=dist(spacing),mandatory_spacing_frames=dist(mandatory_spacing),bonus_round_counts=dict(collections.Counter(bonus_counts)),bonus_alerts=bonus_alerts[:100],bonus_alert_count=len(bonus_alerts),cross_round_count=len(round_cross),cross_round_examples=round_cross[:25],first_score_cap_frame=cap_frame,cap_level=cap_level,first_level255_frame=first255,max_unresolved=max_unresolved,stats=dict(stats),near_deadline_states=near[:300])
 for lv,vals in r['levelstats'].items():all_level[int(lv)].update(vals)
 print(folder.name,'complete',r['active'],'cap',cap_frame,'mandatory spacing',report[folder.name]['mandatory_spacing_frames']['min'],'cross',len(round_cross),'alerts',len(bonus_alerts),flush=True)
(root/'analysis').mkdir(exist_ok=True);(root/'analysis'/'natural_metrics.json').write_text(json.dumps(report,indent=2)); fields=sorted({k for v in all_level.values() for k in v});
with (root/'analysis'/'level_statistics.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['level']+fields);[w.writerow([lv]+[vals.get(k,0) for k in fields]) for lv,vals in sorted(all_level.items())]
