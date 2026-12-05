"""Bounded fairness model from actual E1E RAM, with natural controller-replay counterfactuals.
Model considers existing mandatory objects only; assumes every future mandatory verdict succeeds.
No claim that late infeasibility is game-created, no RAM injection in actual counterfactuals.
"""
import pathlib,sys,gzip,json,collections,functools,hashlib,struct
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent.parent;raw=root/'raw';out=raw/'fairness';out.mkdir(exist_ok=True);rom=root/'E1E.bin';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b';so=root/'reference/health/cores/stella_closure.so'
H=24
def movement(lv,ph,base,v):
 if not v:return base+int(ph%8<[0,0,0,0,0,2,2,4,4,6,6,0,0,2,2,3][min(lv,15)])
 return base+int((4<=lv<7 and ph%2==1) or (lv>=9 and ((ph%2==0) if lv>=13 and ph&32 else ph%4==0)))
def deadlines(p):
 phase=p[24];mp=p[70];lv=p[5];base=p[69];rem=p[6];lanes=p[2];kind=list(p[11:15]);pos=list(p[15:19]);ev={}
 for t in range(1,H+1):
  phase=(phase+1)%6
  if phase==0:continue
  mp=(mp+1)&255
  for j in range(lanes):
   if kind[j] not in (1,2,7):continue
   pos[j]+=movement(lv,mp,base,p[86])
   if pos[j]<112:continue
   if kind[j] in (1,2):
    ev.setdefault(t,[]).append((j,kind[j]==1));rem-=1
    if not rem:
     rem=8;lv=min(255,lv+1)
     if lanes==4 and lv>=(7 if p[86] else 11):base=2
   kind[j]=0
 return ev
def solve(p,events):
 if not events:return []
 horizon=max(events);init=(p[3],p[4],bool(p[25]),-1 if p[26]==32 else 1 if p[26]==16 else 0,p[27]);count=0
 @functools.lru_cache(None)
 def dfs(t,k,g,held,old,delay):
  nonlocal count;count+=1
  if count>300000:raise RuntimeError('model resource limit')
  if t>horizon:return ()
  future=sorted((tt,j,w) for tt,ee in events.items() if tt>=t for j,w in ee if bool(g&(1<<j))!=w);target=future[0][1] if future else k;dr=(target>k)-(target<k);wish=bool(future and target==k and not held)
  for fire,d in dict.fromkeys([(wish,dr),(False,0)]+[(fire,d) for fire in (False,True) for d in (0,-1,1)]):
   ng=g^((1<<k) if fire and not held else 0);nk=k;nd=delay;no=old
   if d==0:nd=0;no=0
   elif d!=old or delay==1:no=d;nd=10;nk=max(0,min(p[2]-1,k+d))
   else:nd=(delay-1)&255
   if any(bool(ng&(1<<j))!=w for j,w in events.get(t,[])):continue
   sub=dfs(t+1,nk,ng,fire,no,nd)
   if sub is not None:return ((1 if fire else 0)|(16 if d==-1 else 32 if d==1 else 0),)+sub
  return None
 try:ans=dfs(1,*init);return list(ans) if ans is not None else None
 except RuntimeError:return 'limit'
profiles=['experienced','expert','risk_taker','pixel_slow','panicker','casual','beginner','chaotic','distracted'];cases=[];actual_candidates=[]
for name in profiles:
 d=gzip.decompress((raw/name/'states.bin.gz').read_bytes());states=[d[i+2:i+130] for i in range(0,len(d),130)];picked=0;prev=-100;losses=[]
 for i in range(1,min(len(states),40000)):
  p,q=states[i-1],states[i]
  if p[0]==1 and q[1]<p[1] and q[0] in (1,2):losses.append(i)
 # Choose snapshots close to actual losses and spaced multi-deadline states.
 cand=list(dict.fromkeys([max(0,f-12) for f in losses[:15]]+list(range(20,min(len(states),40000)-H,11))))
 for f in cand:
  if any(abs(f-x['frame'])<18 for x in cases if x['profile']==name):continue
  p=states[f]
  if p[0]!=1 or p[2]!=4:continue
  ev=deadlines(p)
  if sum(map(len,ev.values()))<2 and f not in {max(0,i-12) for i in losses[:15]}:continue
  if not ev:continue
  ans=solve(p,ev);h=max(ev);observed=min(x[1] for x in states[f+1:f+h+1]);row=dict(profile=name,frame=f,state=p.hex(),events=ev,plan=ans,recorded_min_lives=observed,initial_lives=p[1]);cases.append(row);picked+=1
  if isinstance(ans,list) and observed<p[1] and f<16000:actual_candidates.append(row)
  if picked>=18:break
 print(name,picked,flush=True)
actual=[]
for j,row in enumerate(actual_candidates[:6]):
 name=row['profile'];f=row['frame'];inp=(raw/name/'inputs.u16le').read_bytes();d=gzip.decompress((raw/name/'states.bin.gz').read_bytes());dest=out/f'counterfactual_{j}';dest.mkdir(exist_ok=True);c=Core(str(so),str(rom),dest,0);match=True
 for i in range(f+1):
  m=int.from_bytes(inp[2*i:2*i+2],'little');c.run({k for k in range(16) if m&(1<<k)},i)
  if c.memory()[:91]!=d[130*i+2:130*i+93]:match=False;break
 ss=[]
 if match:
  c.snapshot(f)
  for i,m in enumerate(row['plan'],1):c.run({k for k in range(16) if m&(1<<k)},f+i);ss.append(c.memory()[:91].hex())
  c.snapshot(f+len(row['plan']))
 c.close();actual.append(dict(profile=name,frame=f,prefix_exact_allocated_ram=match,original_min=row['recorded_min_lives'],alternative_min=min((bytes.fromhex(x)[1] for x in ss),default=None),initial=row['initial_lives'],alternate_inputs=row['plan'],alternate_states=ss,events=row['events']))
res=dict(horizon=H,model_cases=len(cases),feasible=sum(isinstance(x['plan'],list) for x in cases),infeasible=sum(x['plan'] is None for x in cases),limits=sum(x['plan']=='limit' for x in cases),cases=cases,actual=actual,scope='Existing objects, max 24 callbacks, new spawn cannot reach within horizon at valid speed, level/phase effects modeled, no proof of global fairness or universal reachability. Late infeasible state may be prior player choice. No forced RAM in actual alternative replay.')
(out/'result.json').write_text(json.dumps(res,indent=2));print({k:v for k,v in res.items() if k not in ('cases','actual')},'actual',[(x['profile'],x['frame'],x['prefix_exact_allocated_ram'],x['original_min'],x['alternative_min']) for x in actual],flush=True)
