#!/usr/bin/env python3
"""Deterministic CPU-only controller trace; single nominal joystick, neutral switches.
No F6, TIA, timer or visual simulation. No state injection during each run after NewGame.
"""
import json,random
from directed_cpu import *
def run(seed,variant,frames=12000,policy="target"):
 assert policy in ("target","random")
 m=prepare();put(m,'rng',0xa7);put(m,'variant',variant);call(m,'NewGame');rng=random.Random(seed)
 choices=[(0xff,0x80),(0xef,0x80),(0xdf,0x80),(0xff,0)]
 nearest=999;nearpairs=0; shared=0; rounds=0; deaths=0; nstart=0; heldfire=False
 for frame in range(frames):
  if get(m,'mode')==2 and get(m,'flashTimer')==0:
   m[0xc]=0x80 if heldfire else 0;heldfire=not heldfire;m[0x280]=0xff
  else:
   moving=[]
   for i in range(get(m,'active')):
    k=get(m,'kind',i)
    if k in (1,2,7):moving.append((get(m,'pos',i),i,k))
   for ai,(p,i,k) in enumerate(moving):
    for q,j,t in moving[ai+1:]:
     nearest=min(nearest,abs(p-q))
     if abs(p-q)<=3:nearpairs+=1
   # Actual input schedule: nearest wrongly gated object; directional repeat via game.
   bad=[(p,i,k) for p,i,k in moving if ((get(m,'gates')>>i)&1)!=(k in (1,7))]
   if bad:
    p,i,k=max(bad); keeper=get(m,'keeper')
    if i==keeper: joy=0xff; fire=0 if not heldfire else 0x80
    else: joy=0xef if i<keeper else 0xdf;fire=0x80
   else: joy,fire=(0xff,0x80)
   if policy=='random': joy,fire=rng.choice(choices)
   heldfire=fire==0;m[0x280]=joy;m[0xc]=fire
   # Conservative arrival candidates: a 1..3 pixel step could reach 112.
   if sum(109<=p<112 for p,i,k in moving)>1:shared+=1
  prior=get(m,'lives');oldmode=get(m,'mode');oldlev=get(m,'level');call(m,'Update');deaths+=get(m,'lives')<prior
  if get(m,'level')!=oldlev:rounds+=1
  if oldmode==2 and get(m,'mode')==1:nstart+=1
 return dict(seed=seed,policy=policy,variant=variant,frames=frames,minimum_pair_separation=nearest if nearest!=999 else None,pair_frames_with_separation_at_most_3=nearpairs,candidate_shared_arrivals=shared,life_losses=deaths,level_increases=rounds,restarts=nstart,scope='CPU-only deterministic input, no TIA or F6')
if __name__=='__main__':
 for mode in (0,1):
  for policy in ('target','random'):print(json.dumps(run(2600,mode,policy=policy)),flush=True)
