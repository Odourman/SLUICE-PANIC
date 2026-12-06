"""Natural actual controller tests of source-derived edge/repeat ordering, no RAM writes."""
import sys,json,pathlib
from fairness_v2 import ROOT,LAB
sys.path.insert(0,str(LAB/'pach/tools'));from stella_libretro import Core
from agents import ROM,SO
out=ROOT/'checkpoint/input_probe';out.mkdir(exist_ok=True)
for v in ('E1E','FLOW_OPT'):
 d=out/v;d.mkdir(exist_ok=True);c=Core(str(SO),str(ROM[v]),d,0);rows=[]
 for f in range(90):
  keys=set()
  if f==4:keys={2}
  if f==30:keys={0}
  if 32<=f<=56:keys={5}
  if f==58:keys={0,4}
  if 59<=f<=63:keys={0}
  if f==65:keys={0,4}
  if 66<=f<=77:keys={4}
  if f==79:keys={4,5}
  if f==80:keys={5}
  c.run(keys,f);r=c.memory();rows.append({'f':f,'keys':sorted(keys),'mode':r[0],'keeper':r[3],'gates':r[4],'lives':r[1],'fireHeld':r[25],'oldDir':r[26],'moveDelay':r[27]})
 c.close();(d/'rows.json').write_text(json.dumps(rows,indent=2));q=lambda f,k:rows[f][k]
 assert q(31,'keeper')==0 and q(32,'keeper')==1 and q(41,'keeper')==1 and q(42,'keeper')==2 and q(51,'keeper')==2 and q(52,'keeper')==3
 assert q(58,'gates')==q(57,'gates')^8 and q(58,'keeper')==2
 assert q(63,'gates')==q(58,'gates') and q(64,'fireHeld')==0
 assert q(65,'gates')==q(64,'gates')^4 and q(65,'keeper')==1 and q(74,'keeper')==1 and q(75,'keeper')==0
 assert q(78,'oldDir')==0 and q(79,'keeper')==1 and q(80,'keeper')==1 # Stella resolves simultaneous opposite directions to Down; not raw SWCHA neutral
 print(v,'NATURAL INPUT ORDER/HELD REPEAT/FIRE RELEASE PASS')
