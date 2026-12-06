"""Finalist phase-sweep on new held-out natural no-loss trajectories, same pulse constraints."""
import collections,json,gzip,numpy as np
from fairness_v2 import ROOT,events,solve
OUT=ROOT/'checkpoint';records=[]
for seed in (17041,23011):
 for v in ('E1E','FLOW_OPT','LATE_RAMP'):
  for m in (0,1):
   p=OUT/'agents'/f'{v}_{m}_precision_{seed}'/'states.bin.gz';s=np.frombuffer(gzip.decompress(p.read_bytes()),np.uint8).reshape(-1,130)[:,2:];tasks=events(s);begin=int(np.where(s[:,0]==1)[0][0])+1;win=[]
   for st in range(begin,len(s),1200):
    en=min(st+1199,len(s)-1);phases=[solve(s,tasks,st,en,12,8,ph,True)[0] for ph in range(8)];sensitivity=solve(s,tasks,st,en,18,12,0,True)[0];win.append({'start':st,'end':en,'level':int(s[st,5]),'phase12_8':phases,'sensitivity18_12_phase0':sensitivity})
   rec={'seed':seed,'variant':v,'mode':m,'windows':len(win),'all8':sum(all(w['phase12_8']) for w in win),'any8':sum(any(w['phase12_8']) for w in win),'sensitivity18_12':sum(w['sensitivity18_12_phase0'] for w in win),'details':win};records.append(rec);print({k:v for k,v in rec.items() if k!='details'},flush=True)
(OUT/'fairness_final.json').write_text(json.dumps(records,indent=2))
