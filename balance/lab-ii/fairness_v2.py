"""Constrained offline pulse scheduling on recorded natural no-loss traces.
A pulse can FIRE on the old keeper then move one lane, exactly as bank0 ReadFire/ReadMove.
All intermediate frames neutral; no held-repeat modelling. Omniscient positioning;
not a causal agent, human fairness claim or proof of impossibility.
"""
import collections, gzip, json, pathlib, numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[1]; LAB=ROOT/'lab'
def load(v,mode):
 return np.frombuffer(gzip.decompress((LAB/f'runs/{v}_{mode}_precision_9929/states.bin.gz').read_bytes()),np.uint8).reshape(-1,130)
def events(s,bonus=False):
 born=[None]*4; t=[]
 for i in range(1,len(s)):
  a,b=s[i-1],s[i]
  if b[0]!=1:continue
  for j in range(4):
   if a[11+j]==0 and b[11+j] in (1,2,7):born[j]=i
   if a[11+j] in (1,2) and b[11+j] in (3,4):
    assert born[j] is not None;t.append((born[j],i,j,int(a[11+j]==1),False));born[j]=None
   elif a[11+j]==7 and b[11+j] in (0,8):
    if bonus and born[j] is not None:t.append((born[j],i,j,int(b[11+j]==8),True))
    born[j]=None
 return t

def solve(s,tasks,start,end,lag,cad,phase,combined):
 due=collections.defaultdict(list);qs=[[] for _ in range(4)]
 for r,d,j,w,b in tasks:
  if d>=start:
   qs[j].append((r+lag,d,w));
   if d<=end:due[d].append((j,w))
 queues=[collections.deque(sorted(x,key=lambda t:t[1])) for x in qs]
 states={(int(s[start-1,3]),int(s[start-1,4])):None};history=[]
 for f in range(start,end+1):
  slot=f%cad==phase
  if not slot and f not in due:continue
  if slot:
   prev=states; nxt={}; lanes=int(s[f-1,2]);
   for k,g in prev:
    for fire in (0,1):
     # actual edge at first frame must respect the recorded prefix's fireHeld.
     if fire and (not queues[k] or not (queues[k][0][0]<=f<=queues[k][0][1]) or (g>>k)&1==queues[k][0][2] or (f==start and s[f-1,25])):continue
     for mv in (0,-1,1):
      if not combined and fire and mv:continue
      # First slot could inherit a direction held by prefix; do not pretend it is a fresh edge.
      if mv and f==start and int(s[f-1,26])==(32 if mv==-1 else 16) and int(s[f-1,27])!=1:continue
      kk=max(0,min(lanes-1,k+mv));gg=g^((1<<k) if fire else 0)
      nxt.setdefault((kk,gg),((k,g),(1 if fire else 0)|(16 if mv==-1 else 32 if mv==1 else 0)))
   states=nxt
  if f in due:
   states={x:v for x,v in states.items() if all((x[1]>>j)&1==w for j,w in due[f])}
   for j,w in due[f]:queues[j].popleft()
  if not states:return False,f,{}
  if slot:history.append((f,states))
 # Recover one schedule, preferring unchanged gates/keeper at the end if possible.
 target=(int(s[end,3]),int(s[end,4])); x=target if target in states else next(iter(states)); replay={}
 for f,parents in reversed(history):
  x,mask=parents[x];replay[f]=mask
 return True,None,replay

def main():
 old=json.loads((LAB/'fairness_windows.json').read_text()); res=[]; replays=[]
 for v in ('E1E','FLOW'):
  for mode in (0,1):
   data=load(v,mode);s=data[:,2:];tasks=events(s);tb=events(s,True)
   windows=next(x['details'] for x in old['runs'] if x['variant']==v and x['mode']==mode and x['lag_frames']==12 and x['cadence_frames']==8)
   for w in windows:
    st,en=w['start'],w['end'];out={**w,'variant':v,'mode':mode}
    for comb in (False,True):
     ok=[]
     for ph in range(8):
      y,fail,rep=solve(s,tasks,st,en,12,8,ph,comb);ok.append(y)
     out['combined' if comb else 'single']=ok
    if not w['feasible'] and v=='FLOW' and mode==1:
     # Require same optional bonus verdict to preserve spawn/retirement trajectory when possible.
     for ph in range(8):
      y,fail,rep=solve(s,tb,st,en,12,8,ph,True)
      if y:
       replays.append({'start':st,'end':en,'level':w['level'],'phase':ph,'mask':rep});break
    res.append(out)
 (ROOT/'checkpoint/fairness_v2.json').write_text(json.dumps(res,indent=2));(ROOT/'checkpoint/counterfactual_inputs.json').write_text(json.dumps(replays,indent=2))
 for v in ('E1E','FLOW'):
  for m in (0,1):
   rr=[x for x in res if x['variant']==v and x['mode']==m];print(v,m,'old',sum(x['feasible'] for x in rr),'single phase0',sum(x['single'][0] for x in rr),'combined phase0',sum(x['combined'][0] for x in rr),'combined all phases',sum(all(x['combined']) for x in rr),'combined any',sum(any(x['combined']) for x in rr),flush=True)
 print('Counterfactual candidates',[(x['level'],x['phase']) for x in replays]);print('old fails',[(x['level'],x['single'],x['combined']) for x in res if not x['feasible']])
if __name__=='__main__':main()
