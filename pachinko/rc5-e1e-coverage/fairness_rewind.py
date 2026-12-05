import ast,pathlib,functools,collections,json,gzip,hashlib,struct
import numpy as np
from stella_libretro import Core
root=pathlib.Path(__file__).parent;prior=root.parent/'prior';out=root/'fairness';H=24
src=ast.parse((prior/'tools/fairness_e1e.py').read_text());exec(compile(ast.Module(body=[x for x in src.body if isinstance(x,ast.FunctionDef) and x.name in ('movement','deadlines','solve')],type_ignores=[]),'prior_solver','exec'))
old=json.loads((out/'result.json').read_text());rows=[]
for i,row in enumerate(x for x in old['cases'] if x['mandatory_plan'] is None):
 name=row['profile'];late=row['frame'];data=np.frombuffer(gzip.decompress((prior/'raw'/name/'states.bin.gz').read_bytes()),dtype=np.uint8).reshape(-1,130);target=late+1;plan=None;f=None
 for n in range(1,24):
  k=late-n;p=data[k,2:].tobytes();ev=deadlines(p)
  if p[0]!=1 or max(ev,default=0)<target-k:continue
  q=solve(p,ev)
  if isinstance(q,list):plan=q;f=k;break
 if f is None:rows.append(dict(profile=name,late=late,rewind_found=False));continue
 dest=out/f'rewind_{i}';dest.mkdir(exist_ok=True);rom=prior/'E1E.bin';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b';c=Core(str(prior/'reference/health/cores/stella_closure.so'),str(rom),dest,0);match=True
 for k in range(f+1):
  m=int(data[k,0])+256*int(data[k,1]);c.run({j for j in range(16) if m&(1<<j)},k)
  if c.memory()[:91]!=data[k,2:93].tobytes():match=False;break
 alt=[];c.snapshot(f)
 if match:
  for k,m in enumerate(plan,1):c.run({j for j in range(16) if m&(1<<j)},f+k);alt.append(c.memory()[:91].hex())
  c.snapshot(f+len(alt))
 c.close();rows.append(dict(profile=name,late=late,rewind_found=True,frame=f,prefix_equal=match,initial=int(data[f,3]),original_min=int(data[f+1:f+len(alt)+1,3].min()) if alt else None,alternate_min=min((bytes.fromhex(x)[1] for x in alt),default=None),plan=plan,states=alt))
(out/'rewind.json').write_text(json.dumps(rows,indent=2));print([{k:v for k,v in x.items() if k not in ('states','plan')} for x in rows])
