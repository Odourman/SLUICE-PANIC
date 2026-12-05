"""Natural controller-only title idle, play, held FIRE collapse, restart, record continuity."""
import pathlib,hashlib,json,gzip,struct,collections,wave
from stella_libretro import Core
import numpy as np
root=pathlib.Path(__file__).parent;prior=root.parent/'prior';out=root/'lifecycle';out.mkdir(exist_ok=True);rom=prior/'E1E.bin';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b';c=Core(str(prior/'reference/health/cores/stella_closure.so'),str(rom),out,0);f=0;rows=[];raw=gzip.open(out/'states.bin.gz','wb');checks=[];events=[]
def step(keys=()):
 global f
 c.run(keys,f);r=c.memory();raw.write(struct.pack('<H',sum(1<<j for j in keys))+r);f+=1;return r
for _ in range(8):r=step()
# 90 seconds of title inactivity, then select once and fire.
first=hashlib.sha256(c.pixels).hexdigest();stable=True
for i in range(5400):
 r=step();stable&=r[0]==0
 if i%600==0:stable&=hashlib.sha256(c.pixels).hexdigest()==first
checks.append(['title 5400 idle, sampled static',bool(stable)]);c.snapshot(f-1)
r=step([2]);checks.append(['SELECT after idle',r[0]==0 and r[86]==1]);r=step();r=step([0]);checks.append(['FIRE after title idle',r[0]==1 and r[1]==3 and r[5]==7]);
for i in range(650):
 keys=set()
 if i%4==0 and r[0]==1:
  q=[(r[15+j],j) for j in range(r[2]) if r[11+j] in (1,2) and bool(r[4]&(1<<j))!=(r[11+j]==1)]
  if q:
   _,j=max(q);keys={0 if j==r[3] else 4 if j<r[3] else 5}
 r=step(keys)
# Let natural loss and collapse occur, hold FIRE through collapse and beyond. No resets/injection.
for _ in range(3000):
 r=step()
 if r[0]==2 and r[32]>1:break
checks.append(['natural terminal collapse',r[0]==2 and r[32]>1]);best=r[88:91];score=r[8:11];tim=r[32];states=[]
for _ in range(160):
 r=step([0]);states.append((r[0],r[32],r[8:11].hex(),r[88:91].hex()))
checks.append(['held FIRE throughout collapse does not restart',all(x[0]==2 and x[2]==score.hex() and x[3]==best.hex() for x in states) and r[32]==0]);r=step();c.snapshot(f-1);h=hashlib.sha256(c.pixels).hexdigest();stable=True
for i in range(5400):
 r=step();stable&=r[0]==2 and r[8:11]==score and r[88:91]==best
 if i%600==0:stable&=hashlib.sha256(c.pixels).hexdigest()==h
checks.append(['Game Over 5400 idle, final score record retained',bool(stable)]);r=step([0]);checks.append(['restart after long idle',r[0]==1 and r[1]==3 and r[88:91]==best and r[8:11]==bytes(3)]);r=step();r=step([2,3,0]);checks.append(['simultaneous SELECT RESET FIRE, initialized game',r[0]==1 and r[1]==3 and r[86]==1 and r[88:91]==best]);c.snapshot(f-1);c.close();raw.close();res=dict(callbacks=f,checks=checks,score=score.hex(),best=best.hex(),collapse_start_timer=tim,held_states=states,scope='Natural controller-only; static pixel hashes sampled every 600 frames, RAM checked each idle frame.');(out/'result.json').write_text(json.dumps(res,indent=2));print(json.dumps({k:v for k,v in res.items() if k!='held_states'},indent=2))
