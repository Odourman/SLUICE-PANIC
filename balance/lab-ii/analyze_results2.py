"""Derive comparable first-session metrics from raw controller/RAM traces; no replay duplicates counted."""
import collections,csv,gzip,json,pathlib,numpy as np
OUT=pathlib.Path(__file__).parent; allrows=[];stage=[];diff=[];raster=collections.Counter();phase_seed={};band_edges=[1,8,16,24,48,80,96,128,256]
for p in sorted((OUT/'agents').glob('*/result.json')):
 a=json.loads(p.read_text());data=np.frombuffer(gzip.decompress((p.parent/'states.bin.gz').read_bytes()),np.uint8).reshape(-1,130);s=data[:,2:];idx=np.where(s[:,0]==1)[0];assert len(idx)==a['active'];start=int(idx[0]);active=len(idx);end=len(s)-1;prev=s[:-1];post=s[1:];act=prev[:,0]==1;f=np.arange(1,len(s));# Input uses previous-frame state, then verdicts in the same frame.
 deaths=np.where(act&(post[:,29]==2)&(post[:,30]==20))[0]+1
 net=prev[:,1].astype(int)-post[:,1].astype(int);netloss=int(np.maximum(net[act],0).sum());expected=int(len(deaths));
 if expected!=netloss:diff.append((p.parent.name,netloss,expected))
 lossflag=np.isin(f,deaths);extras=int(np.maximum(post[:,1].astype(int)-prev[:,1].astype(int)+lossflag,0)[act].sum());judge=np.where(act,(prev[:,6].astype(int)-post[:,6].astype(int))%8,0);simult=int((judge>1).sum());jframes=f[judge>0];gap_min=0 if simult else int(np.min(np.diff(jframes))) if len(jframes)>1 else None
 masks=data[:,0].astype(int)+256*data[:,1].astype(int);pulse=masks[1:]!=0;combo=((masks[1:]&1)!=0)&((masks[1:]&48)!=0)
 kinds=s[:,11:15];objects=np.isin(kinds,(1,2,7)).sum(axis=1);born=[None]*4;travel=[];spawn=[]
 for ff in range(start+1,len(s)):
  if s[ff-1,0]!=1:continue
  for j in range(4):
   if kinds[ff-1,j]==0 and kinds[ff,j] in (1,2,7):born[j]=ff;spawn.append((int(ff),j,int(kinds[ff,j])))
   if kinds[ff-1,j] in (1,2) and kinds[ff,j] in (3,4) and born[j] is not None:travel.append(ff-born[j]);born[j]=None
  if ff in deaths:born=[None]*4
 # Note: travel samples successful visible verdicts only; simultaneous successes cleared by a mistake may not be observable.
 ratio=lambda x:round(float(x)*3600/max(1,active),3)
 r=dict(variant=a['variant'],mode=a['mode'],profile=a['profile'],seed=a['seed'],start_frame=start,start_rng=int(s[start,23]),callbacks=len(s),active=active,seconds=round(active/60,3),level=a['level'],score=a['score'],loss_events=expected,net_life_decreases=netloss,extra_lives=extras,first_loss_frames=int(deaths[0]-start) if len(deaths) else None,gameover=int(a['gameover']),censored=int(not a['gameover']),judgments=int(judge.sum()),judgments_per_min=ratio(judge.sum()),actions=int(pulse[act].sum()),actions_per_min=ratio(pulse[act].sum()),combined_pulses=int(combo[act].sum()),moves=int(((prev[:,3]!=post[:,3])&act).sum()),toggles=int(((prev[:,4]!=post[:,4])&act).sum()),mean_objects=round(float(objects[idx].mean()),4),min_judgment_gap=gap_min,simultaneous_judgment_frames=simult,travel_samples=len(travel),travel_p10=float(np.percentile(travel,10)) if travel else None,travel_p50=float(np.median(travel)) if travel else None,max_os=a['max_os'],max_vb=a['max_vb'],min_sp=a['min_sp'],reserved=a['reserved'],complete_raster_samples=a['raster'].get('19912',0),bad_raster_samples=sum(v for k,v in a['raster'].items() if k not in ('19912','19905')))
 allrows.append(r);raster.update(a['raster']);phase_seed[(a['seed'],a['mode'])]=int(s[start,23]);
 for lo,hi in zip(band_edges,band_edges[1:]):
  q=act&(prev[:,5]>=lo)&(prev[:,5]<hi);n=int(q.sum());
  if n:stage.append(dict(variant=a['variant'],mode=a['mode'],profile=a['profile'],seed=a['seed'],lo=lo,hi=hi-1,frames=n,judgments=int(judge[q].sum()),losses=int(lossflag[q].sum()),actions=int(pulse[q].sum()),objects_mean=round(float(objects[:-1][q].mean()),4),judgments_per_min=round(float(judge[q].sum())*3600/n,3),actions_per_min=round(float(pulse[q].sum())*3600/n,3)))
 if a['profile']=='precision':
  seq=[k for ff,j,k in spawn if k in (1,2)];longest=max((len(list(g)) for k,g in __import__('itertools').groupby(seq)),default=0);freq=collections.Counter(seq);r.update(spawns=len(seq),fish_share=round(freq[1]/max(1,len(seq)),4),max_same_kind_run=longest)
 else:r.update(spawns='',fish_share='',max_same_kind_run='')
for name,rows in [('trial_metrics.csv',allrows),('stage_metrics.csv',stage)]:
 with (OUT/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
res={'runs':len(allrows),'callbacks':sum(r['callbacks'] for r in allrows),'active':sum(r['active'] for r in allrows),'raster':dict(raster),'bad_raster':sum(r['bad_raster_samples'] for r in allrows),'reserved':sum(r['reserved'] for r in allrows),'max_os':max(r['max_os'] for r in allrows),'max_vb':max(r['max_vb'] for r in allrows),'min_sp':min(r['min_sp'] for r in allrows),'net_vs_pose_loss_diffs':diff,'start_rngs':{str(k):v for k,v in phase_seed.items()}}
(OUT/'trial_totals.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
