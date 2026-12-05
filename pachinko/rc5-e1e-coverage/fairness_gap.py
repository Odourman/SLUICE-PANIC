"""New bounded model cases from selected naturally reached windows, with real alternate inputs; reuse prior solver method, not old case counts."""
import pathlib,ast,functools,collections,json,gzip,hashlib,struct
import numpy as np
from stella_libretro import Core
root=pathlib.Path(__file__).parent;prior=root.parent/'prior';out=root/'fairness';out.mkdir(exist_ok=True);H=24
src=ast.parse((prior/'tools/fairness_e1e.py').read_text());exec(compile(ast.Module(body=[x for x in src.body if isinstance(x,ast.FunctionDef) and x.name in ('movement','deadlines','solve')],type_ignores=[]),'prior_solver','exec'))
old=json.loads((prior/'raw/fairness/result.json').read_text());oldkeys={(x['profile'],x['frame']) for x in old['cases']};cases=[];actual=[]
# Bonus deadline from same movement model; optional bonus goal cannot be used as evidence of mandatory unfairness.
def optional_events(p,ev):
 ev={t:list(x) for t,x in ev.items()};phase=p[24];mp=p[70];lv=p[5];base=p[69];rem=p[6];lanes=p[2];kind=list(p[11:15]);pos=list(p[15:19]);bonus=[]
 for t in range(1,H+1):
  phase=(phase+1)%6
  if phase==0:continue
  mp=(mp+1)&255
  for j in range(lanes):
   if kind[j] not in (1,2,7):continue
   pos[j]+=movement(lv,mp,base,p[86])
   if pos[j]<112:continue
   if kind[j]==7:ev.setdefault(t,[]).append((j,True));bonus.append((t,j))
   else:
    rem-=1
    if not rem:
     rem=8;lv=min(255,lv+1)
     if lanes==4 and lv>=(7 if p[86] else 11):base=2
   kind[j]=0
 return ev,bonus
for name in ['panicker','saboteur','risk_taker','experienced']:
 win=json.loads((root/'selected_windows.json').read_text())[name];raw=gzip.decompress((prior/'raw'/name/'states.bin.gz').read_bytes());s=np.frombuffer(raw,dtype=np.uint8).reshape(-1,130);states=s[:,2:];choices=[]
 for f in range(win['start'],win['end']-H):
  p=states[f].tobytes();
  if p[0]!=1 or (name,f) in oldkeys:continue
  ev=deadlines(p);oe,bo=optional_events(p,ev);n=sum(map(len,ev.values()));
  if not n:continue
  observed=int(states[f+1:f+H+1,1].min());ob=sum(k in (1,2,7) for k in p[11:15]);score=n*10+ob*3+len(bo)*20+(observed<p[1])*10
  choices.append((score,f,p,ev,oe,bo,observed))
 picked=[]
 for _,f,p,ev,oe,bo,observed in sorted(choices,reverse=True):
  if any(abs(f-x)<10 for x in picked):continue
  picked.append(f);mandatory=solve(p,ev);optional=solve(p,oe) if bo else None;cases.append(dict(profile=name,frame=f,initial_lives=p[1],objects=list(p[11:15]),positions=list(p[15:19]),events=ev,bonus=bo,mandatory_plan=mandatory,bonus_plan=optional,original_min=observed,ram=p[:91].hex()))
  if len(picked)>=6:break
# New actual counterfactuals selected for shortest naturally reached prefix where prior input loses and model says avoidable.
candidates=sorted([x for x in cases if isinstance(x['mandatory_plan'],list) and x['original_min']<x['initial_lives']],key=lambda x:x['frame'])[:3]
for i,row in enumerate(candidates):
 name=row['profile'];f=row['frame'];raw=gzip.decompress((prior/'raw'/name/'states.bin.gz').read_bytes());data=np.frombuffer(raw,dtype=np.uint8).reshape(-1,130);dest=out/f'counter_{i}';dest.mkdir(exist_ok=True);rom=prior/'E1E.bin';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b';c=Core(str(prior/'reference/health/cores/stella_closure.so'),str(rom),dest,0);match=True
 for k in range(f+1):
  m=int(data[k,0])+256*int(data[k,1]);c.run({j for j in range(16) if m&(1<<j)},k)
  if c.memory()[:91]!=data[k,2:93].tobytes():match=False;break
 alt=[];c.snapshot(f)
 if match:
  # The observed minimum should be measured over SAME alternate horizon, not the full 24 if solver stops earlier.
  for k,m in enumerate(row['mandatory_plan'],1):c.run({j for j in range(16) if m&(1<<j)},f+k);alt.append(c.memory()[:91].hex())
  c.snapshot(f+len(alt))
 c.close();orig=int(data[f+1:f+len(alt)+1,3].min()) if alt else None;actual.append(dict(profile=name,frame=f,match=match,horizon=len(alt),initial=row['initial_lives'],original_min_same_horizon=orig,alt_min=min((bytes.fromhex(x)[1] for x in alt),default=None),alt_states=alt,inputs=row['mandatory_plan']))
res=dict(cases=cases,model_mandatory_feasible=sum(isinstance(x['mandatory_plan'],list) for x in cases),model_mandatory_infeasible=sum(x['mandatory_plan'] is None for x in cases),bonus_cases=sum(bool(x['bonus']) for x in cases),bonus_feasible=sum(bool(x['bonus']) and isinstance(x['bonus_plan'],list) for x in cases),actual=actual,scope='Existing objects within 24 frames, not global reachability; optional missed bonus not unfairness; same horizon comparison')
(out/'result.json').write_text(json.dumps(res,indent=2));print({k:v for k,v in res.items() if k not in ('cases','actual')});print([{k:v for k,v in x.items() if k not in ('alt_states','inputs')} for x in actual])
