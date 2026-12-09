"""Small forced rule and red-hit visibility fixtures; separate from natural gameplay."""
from playability import P,ROM,SO,Core,rgb,fixture,SYM,state_score,LUMA
import ctypes as C,json,numpy as np, pathlib,collections
from PIL import Image,ImageDraw
out=P/'directed';out.mkdir(exist_ok=True);c=Core(str(SO),str(ROM),out,0);mem=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2));f=0
for _ in range(8):c.run(set(),f);f+=1
results=[]
for label,k,gate,lv,roundn,lives,dirty,want in [('fish_open',1,1,7,8,2,0,(100,2,7,7)),('bomb_closed',2,0,7,8,2,0,(25,2,7,7)),('bonus_open',7,1,7,8,2,128,(250,2,8,7)),('bonus_closed',7,0,7,8,2,128,(0,2,8,7)),('fish_closed',1,0,7,8,2,0,(0,1,7,7)),('bomb_open',2,1,7,8,2,0,(0,1,7,7)),('clean_round_extra_life',1,1,4,1,2,0,(600,3,8,5))]:
 im=fixture(c,mem,f,phase=0,kind=[k,0,0,0],pos=[111,8,8,8],delay=[0,100,100,100],gates=gate,lives=lives,level=lv,roundN=roundn,dirty=dirty);f+=1;r=c.memory();got=(state_score(r),r[1],r[6],r[5]);results.append(dict(case=label,expected=want,actual=got,pass_=got==want,ram=r[:91].hex()));c.run(set(),f);f+=1;Image.fromarray(rgb(c)).save(out/(label+'.png'))
red=[];imgs=[]
for lv in (4,8,12,16):
 a=fixture(c,mem,f,level=lv,kind=[5,0,0,0],pos=[112,8,8,8],delay=[14,100,100,100],gates=0,flashLane=0,flashTimer=14,flashColor=0x48);f+=1
 # red sprite pixels left of gate x120, exclude gate itself; background median water in far-left central region.
 b=a[48:70,100:120];ref=np.median(a[48:70,30:90],axis=(0,1));mask=np.all(b==[210,81,80],axis=2);v=b[mask];red.append(dict(level=lv,pixels=int(mask.sum()),water=ref.tolist(),red=[210,81,80],mean_luma_difference=float(abs(np.array([210,81,80])@LUMA-ref@LUMA)),rgb_distance=float(np.linalg.norm(np.array([210,81,80])-ref))));imgs.append(a);Image.fromarray(a).save(out/f'red_lv{lv}.png')
c.close();(out/'result.json').write_text(json.dumps(dict(rules=results,red=red,scope='explicit injected fixtures on exact ROM, not natural reachability; one or two callbacks/case'),indent=2));print(results,red)
