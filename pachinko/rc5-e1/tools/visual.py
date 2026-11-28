"""E1 actual-pixel forced diagnostics, independently comparing to blank baseline."""
import pathlib,sys,ctypes as C,hashlib,re,collections,json,itertools, numpy as np
from stella_libretro import Core
from PIL import Image,ImageDraw
root=pathlib.Path(__file__).resolve().parent.parent;out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);rom=root/'SLUICE_PANIC_RC5_E1_NTSC.bin';c=Core(sys.argv[1],str(rom),out,0);assert c.info['rom_sha256']=='698711fbbb8f2a0c71fe86464890d3be35cba312e1df4cdff7653a6adb71bec4';mem=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2));sym={k:int(a,16)&127 for k,a in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',(root/'NTSC.sym').read_text(),re.M)};f=0;records=[];imgs=[]
for _ in range(8):c.run(set(),f);f+=1

def render(kind=0,pos=60,phase=0,color=0,lane=0,level=12,pose=0,gates=15,mode=1,pts=0,best=0,variant=1):
 global f
 bcd=lambda n:[((n//100**j//10)%10)*16+(n//100**j)%10 for j in range(3)]
 d=dict(mode=mode,variant=variant,active=4,keeper=(lane+2)%4,gates=gates,lives=0 if mode==2 else 3,level=level,roundN=8,dirty=0,fireHeld=0,selectHeld=0,resetHeld=0,oldDir=0,moveDelay=0,phase=5,motionPhase=phase,score=bcd(pts),sessionBest=bcd(best),kind=[kind if j==lane else 0 for j in range(4)],pos=[pos if j==lane else 8 for j in range(4)],delay=[color if j==lane else 100 for j in range(4)],speed=2,spawnGap=100,hudValid=0,pose=pose,poseTimer=10,flashTimer=0,bonusTimer=0,snd0=0,snd1=0,priority=0,rng=167)
 for k,v in d.items():
  if isinstance(v,int):mem[sym[k]]=v
  else:mem[sym[k]:sym[k]+len(v)]=v
 c.run(set(),f);f+=1
 a=np.frombuffer(c.pixels,dtype=np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3][:,:,::-1].copy();return a

def save_img(a,label):
 p=out/(label+'.png');Image.fromarray(a).save(p);imgs.append((label,p))
base={}
for lane,level in itertools.product(range(4),(4,8,12,16,20,24,28,32)):
 base[lane,level]=render(lane=lane,level=level)

def test(kind,pos,ph,col,lane,lv,record_image=False):
 a=render(kind,pos,ph,col,lane,lv);ref=base[lane,lv];y0=47+40*lane;y1=y0+25;crop=a[y0:y1,:];r=ref[y0:y1,:]; diff=np.any(crop!=r,axis=2); ys,xs=np.where(diff); colors=collections.Counter(map(tuple,crop[diff]));delta=np.abs(crop.astype(float)@np.array([.2126,.7152,.0722])-r.astype(float)@np.array([.2126,.7152,.0722]));rgb_delta=np.linalg.norm(crop.astype(float)-r.astype(float),axis=2); rec=dict(kind=kind,pos=pos,phase=ph,color=col,lane=lane,level=lv,pixels=int(len(xs)),xmin=int(xs.min()) if len(xs) else None,xmax=int(xs.max()) if len(xs) else None,mean_luma=float(delta[diff].mean()) if len(xs) else None,min_luma=float(delta[diff].min()) if len(xs) else None,mean_rgb=float(rgb_delta[diff].mean()) if len(xs) else None,colors=[[list(map(int,k)),v] for k,v in colors.most_common(5)]);records.append(rec)
 if record_image:save_img(a,f'k{kind}_x{pos}_p{ph}_c{col}_l{lane}_lv{lv}')
for k,lane,pos in itertools.product((1,2,7),range(4),range(8,129)):
 test(k,pos,0,0,lane,12,lane==0 and pos in (8,11,60,111,112,113,128))
for k,lv,ph in itertools.product((1,2,7),(4,8,12,16,20,24,28,32),(0,8,16)):
 for col in range(6) if k==1 else (0,):test(k,60,ph,col,0,lv,ph==0)
for pose,gate in itertools.product(range(3),(0,15)):
 a=render(pose=pose,gates=gate);save_img(a,f'keeper_{pose}_gate{gate}')
# actual text screen variants: independent capture, manual/pixel review rather than OCR claims
for mode,variant,pts in itertools.product((0,2),(0,1),(0,9,99,999,9999,99999,999999)):
 a=render(mode=mode,variant=variant,pts=pts,best=999999);save_img(a,f'text_m{mode}_v{variant}_s{pts}')
c.close();(out/'pixels.json').write_text(json.dumps(records,separators=(',',':')))
# Contact sheet native images; no reconstruction of game graphics.
for index,start in enumerate(range(0,len(imgs),30)):
 batch=imgs[start:start+30];sheet=Image.new('RGB',(5*160,((len(batch)+4)//5)*248),(28,28,28));draw=ImageDraw.Draw(sheet)
 for i,(label,p) in enumerate(batch):
  x=(i%5)*160;y=(i//5)*248;sheet.paste(Image.open(p),(x,y));draw.text((x+1,y+228),label[:25],fill='white')
 sheet.save(out/f'contact_{index}.png')
report=dict(info=c.info,callbacks=f,geometry_cases=len(records),zero_pixel_cases=[r for r in records if not r['pixels']],judgement_edges=[r for r in records if r['pos']==112],palette_cases=[r for r in records if r['pos']==60 and r['lane']==0],image_count=len(imgs));(out/'result.json').write_text(json.dumps(report,indent=2));print('callbacks',f,'cases',len(records),'zero',len(report['zero_pixel_cases']),'edge',[(r['kind'],r['lane'],r['xmin'],r['xmax']) for r in report['judgement_edges']],flush=True)
