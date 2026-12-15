#!/usr/bin/env python3
import json,sys
sys.path.insert(0,'work/closure')
from run_gopher import run
# One correctly delivered fish; second slot inactive via nonzero delay. Score can saturate
# on the fish itself; rerun with 999450 to isolate saturation by +500 clean bonus.
for name,start in [('fish_saturates',999950),('bonus_saturates',999450),('dirty_control',999450)]:
 b=[((start//(100**i)//10)%10)*16+(start//(100**i)%10) for i in range(3)]
 patch={0x81:2,0x85:4,0x86:1,0x87:1 if name=='dirty_control' else 0,0x8b:1,0x8c:0,0x94:200,0x88:b[0],0x89:b[1],0x8a:b[2]}
 r=run(name,patch); out=r['out']; expected='999550' if name=='dirty_control' else '999999'; val=out['8A']+out['89']+out['88'];assert val==expected,(name,val,out)
 assert out['81']==('02' if name=='dirty_control' else '03') and out['85']=='05' and out['86']=='08',(name,out)
 assert out['DA']+out['D9']+out['D8']==expected,(name,out)
 print(json.dumps({'scenario':name,'score_before':start,'score_after':val,'lives_after':out['81'],'bonus_timer_NOT_OBSERVED':True,'level':out['85'],'round':out['86'],'priority':out['A5'],'injected':True,'status':'PASS'}))
