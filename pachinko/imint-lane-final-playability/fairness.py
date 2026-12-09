"""Bounded diagnostic alternatives on actual losses, not a claim about human response."""
import ast,functools,collections,json,gzip,pathlib,hashlib,struct
import numpy as np
from playability import P,ROM,SO,Core
H=24
src=ast.parse((P/'archive_sources/tools/fairness_e1e.py').read_text());exec(compile(ast.Module(body=[x for x in src.body if isinstance(x,ast.FunctionDef) and x.name in ('movement','deadlines','solve')],type_ignores=[]),'prior_solver','exec'))
out=P/'fairness';out.mkdir(exist_ok=True);results=[]
# First two actual losses of each slow profile; try a bounded earlier snapshot with a legal schedule.
for name in ['1_18_12','1_24_16']:
 p=P/'sessions'/name; data=np.frombuffer(gzip.decompress((p/'states.bin.gz').read_bytes()),dtype=np.uint8).reshape(-1,130);losses=json.loads((p/'result.json').read_text())['losses'][:2]
 for loss in losses:
  end=loss['frame'];choice=None;attempts=[]
  for rewind in (1,4,8,12,16,20,24):
   f=end-rewind;state=data[f,2:].tobytes();ev=deadlines(state)
   if state[0]!=1 or max(ev,default=0)<rewind:continue
   plan=solve(state,ev);attempts.append(dict(rewind=rewind,events=ev,feasible=isinstance(plan,list)))
   if isinstance(plan,list):choice=(f,plan,ev);break
  if choice is None:results.append(dict(profile=name,loss=end,attempts=attempts,alternative='not found'));continue
  f,plan,ev=choice;d=out/f'{name}_{end}';d.mkdir(exist_ok=True);c=Core(str(SO),str(ROM),d,0);match=0
  for i in range(f+1):
   mask=int(data[i,0])+256*int(data[i,1]);c.run({k for k in range(16) if mask&(1<<k)},i)
   if c.memory()[:91]!=data[i,2:93].tobytes():break
   match+=1
  alt=[];c.snapshot(f)
  if match==f+1:
   for i,mask in enumerate(plan,1):c.run({k for k in range(16) if mask&(1<<k)},f+i);alt.append(c.memory()[:91].hex())
   c.snapshot(f+len(alt))
  c.close();original=int(data[f+1:f+len(alt)+1,3].min()) if alt else None;new=min((bytes.fromhex(x)[1] for x in alt),default=None);results.append(dict(profile=name,loss=end,frame=f,attempts=attempts,prefix_match=match,prefix_expected=f+1,initial=int(data[f,3]),original_min=original,alternative_min=new,plan=plan,states=alt,events=ev))
(out/'result.json').write_text(json.dumps(results,indent=2));print([{k:v for k,v in x.items() if k not in ('states','attempts')} for x in results])
