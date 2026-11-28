"""Bounded control reachability over 24 video frames, from naturally reached state. Model, not universal proof."""
import pathlib,sys,json,gzip,collections,functools
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent.parent;metrics=json.loads((root/'analysis/natural_metrics.json').read_text());out=root/'analysis';samples=[]
def deadlines(p,H=24):
 phase=p[24];mp=p[70];lv=p[5];base=p[69];rem=p[6];lanes=p[2];k=list(p[11:15]);pos=list(p[15:19]);events={}
 for t in range(1,H+1):
  phase=(phase+1)%6
  if phase==0:continue
  mp=(mp+1)&255
  for j in range(lanes):
   if k[j] not in (1,2,7):continue
   step=base
   if 4<=lv<7:step+=mp&1
   elif lv>=9:step+=int(mp%2==0) if lv>=13 and mp&32 else int(mp%4==0)
   pos[j]+=step
   if pos[j]<112:continue
   if k[j] in (1,2):
    events.setdefault(t,[]).append((j,k[j]==1));rem-=1
    if rem==0:
     rem=8;lv=min(255,lv+1)
     if lanes==4 and lv>=7:base=2
   k[j]=0
 return events

def plan(p,events):
 if not events:return []
 horizon=max(events);init=(p[3],p[4],bool(p[25]),-1 if p[26]==32 else 1 if p[26]==16 else 0,p[27]);visited=0
 @functools.lru_cache(None)
 def dfs(t,keeper,gates,held,old,delay):
  nonlocal visited;visited+=1
  if t>horizon:return ()
  future=[(tt,j,w) for tt,v in events.items() if tt>=t for j,w in v if bool(gates&(1<<j))!=w];future.sort();target=future[0][1] if future else keeper;direction=(target>keeper)-(target<keeper);wish=bool(future and target==keeper and not held)
  options=[(wish,direction),(False,0)]+[(fire,d) for fire in (False,True) for d in (0,-1,1)]
  for fire,d in dict.fromkeys(options):
   ng=gates^((1<<keeper) if fire and not held else 0);nk=keeper;nd=delay;no=old
   if d==0:no=0;nd=0
   elif d!=old or delay==1:no=d;nd=10;nk=max(0,min(p[2]-1,keeper+d))
   else:nd=(delay-1)&255
   if any(bool(ng&(1<<j))!=w for j,w in events.get(t,[])):continue
   sub=dfs(t+1,nk,ng,fire,no,nd)
   if sub is not None:return ((1 if fire else 0)|(16 if d==-1 else 32 if d==1 else 0),)+sub
  return None
 result=dfs(1,*init);return None if result is None else list(result)
for policy,r in metrics.items():
 seen=set();picked=0
 for f,s in r['near_deadline_states']:
  p=bytes.fromhex(s);ev=deadlines(p)
  if sum(len(v) for v in ev.values())<2:continue
  # Spread cases across time, don't count immediately adjacent samples as independent.
  if any(abs(f-x)<12 for x in seen):continue
  seen.add(f);answer=plan(p,ev);samples.append(dict(policy=policy,frame=f,state=s,deadlines={str(k):v for k,v in ev.items()},plan=answer,feasible=answer is not None));picked+=1
  if picked>=30:break
# Counterfactual on actual emulator for a naturally reached reactive state which lost a life over the same horizon.
replays=[];so=sys.argv[1]
for row in samples:
 if row['policy']!='reactive' or not row['feasible']:continue
 folder=root/'raw'/row['policy'];data=gzip.decompress((folder/'states.bin.gz').read_bytes());f=row['frame'];p=bytes.fromhex(row['state']);h=len(row['plan']);old=[data[(i*130)+2:(i+1)*130] for i in range(f+1,f+h+1)];
 if not any(x[1]<p[1] for x in old) or f>20000:continue
 target=out/'counterfactual';target.mkdir(exist_ok=True);c=Core(so,str(root/'SLUICE_PANIC_RC5_E1_NTSC.bin'),target,0);match=True
 for i in range(f+1):
  m=int.from_bytes(data[i*130:i*130+2],'little');c.run({k for k in range(16) if m&(1<<k)},i)
  if c.memory()!=data[i*130+2:(i+1)*130]:match=False;break
 states=[]
 if match:
  c.snapshot(f)
  for j,mask in enumerate(row['plan'],1):c.run({k for k in range(16) if mask&(1<<k)},f+j);states.append(c.memory().hex())
  c.snapshot(f+h)
 c.close();replays.append(dict(frame=f,policy=row['policy'],source_replay_exact=match,initial_lives=p[1],recorded_min_lives=min(x[1] for x in old),alternate_min_lives=min([bytes.fromhex(x)[1] for x in states],default=None),alternate_inputs=row['plan'],alternate_states=states,deadlines=row['deadlines']));break
res=dict(horizon=24,model_cases=len(samples),feasible=sum(x['feasible'] for x in samples),cases=samples,actual_counterfactuals=replays,limitations='Only current objects, all mandatory successes assumed in deadline projection, no fresh objects can reach within horizon given maximum speed and spawn x8; no universal natural reachability proof. Opposed directions excluded; input timing based on source. At already-doomed state a failure is not proof of inherent unfairness.');(out/'fairness.json').write_text(json.dumps(res,indent=2));print('cases',res['model_cases'],'feasible',res['feasible'],'actual',[(x['frame'],x['recorded_min_lives'],x['alternate_min_lives'],x['source_replay_exact']) for x in replays],flush=True)
