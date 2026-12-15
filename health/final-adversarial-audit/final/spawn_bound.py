#!/usr/bin/env python3
"""Conservative analytical bounds, explicitly conditional on source invariants.
No claim of exhaustive machine-state reachability.
"""
from collections import Counter
def speed(mode,l):return 2 if l>=11 or (mode=='expert' and l>=7) else 1
def step(mode,l,phase):
 s=speed(mode,l)
 if mode=='classic':
  table=[0,0,0,0,0,2,2,4,4,6,6,0,0,2,2,3]
  return s+int((phase&7)<table[min(l,15)])
 if l>=13:
  return s+int((phase&1)==0 if phase&32 else (phase&3)==0)
 if l>=9:return s+int((phase&3)==0)
 if l<4 or l>=7:return s
 return s+int((phase&1)!=0)
for mode,levels in [('classic',range(1,255)),('expert',range(7,255))]:
 dist=Counter(); lo=10;hi=0
 for l in levels:
  for phase in range(256):
   a,b=step(mode,l,phase),step(mode,l+1,phase);dist[b-a]+=1;lo=min(lo,a,b);hi=max(hi,a,b)
 print(mode,'step_range',lo,hi,'per_level_step_delta',dict(sorted(dist.items())))
 assert lo>=1 and hi<=3 and max(abs(k) for k in dist)<=1
# See analysis: shared minimum spawn gap 8; earlier needs at most 104 logical ticks
# to cross 112 from 8. At most 4 existing objects plus ceil(104/8) newer spawns
# can reach a scoring outcome; 8 outcomes per round, so at most 3 level changes
# (loose bound even if roundN starts at 1). Each can reduce relative distance <=1.
import math
window=104;max_outcomes=4+math.ceil(window/8);max_level_changes=1+(max_outcomes-1)//8;gap_lower=8-max_level_changes
print('window_ticks',window,'max_outcomes_loose',max_outcomes,'max_level_changes',max_level_changes,'gap_lower',gap_lower,'max_step',3)
assert gap_lower>3
