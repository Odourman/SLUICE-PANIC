"""Pixel-only shape training from explicitly forced emulator fixtures. Holdout labels read AFTER prediction."""
import pathlib,sys,hashlib,ctypes as C,re,json,collections,itertools,random
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent;prior=root.parent/'prior';out=root/'visual';out.mkdir(exist_ok=True);rom=prior/'E1E.bin';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b';so=prior/'reference/health/cores/stella_closure.so'
c=Core(str(so),str(rom),out,0);mem=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2));sym={k:int(a,16)&127 for k,a in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',(prior/'NTSC.sym').read_text(),re.M)};f=0
for _ in range(8):c.run(set(),f);f+=1

def img():return np.frombuffer(c.pixels,dtype=np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3][:,:,::-1].copy()
def render(kind=0,pos=60,phase=0,color=0,lane=0,level=12,gate=15,mode=1,keeper=2):
 global f
 d=dict(mode=mode,variant=1,active=4,keeper=keeper,gates=gate,lives=0 if mode==2 else 3,level=level,roundN=8,dirty=0,fireHeld=0,selectHeld=0,resetHeld=0,oldDir=0,moveDelay=0,phase=5,motionPhase=phase,score=[0,0,0],sessionBest=[0,0,0],kind=[kind if j==lane else 0 for j in range(4)],pos=[pos if j==lane else 8 for j in range(4)],delay=[color if j==lane else 100 for j in range(4)],speed=2,spawnGap=100,hudValid=0,pose=0,poseTimer=10,flashTimer=0,bonusTimer=0,snd0=0,snd1=0,priority=0,rng=167,errorKind=0)
 for k,v in d.items():
  if isinstance(v,int):mem[sym[k]]=v
  else:mem[sym[k]:sym[k]+len(v)]=v
 c.run(set(),f);f+=1;return img(),bytes(mem)

def features(im,j):
 a=im[48+40*j:70+40*j].astype(np.int16);ref=np.median(a[:,126:130],axis=1);b=a[:,8:120];delta=np.max(np.abs(b-ref[:,None,:]),axis=2);m=delta>12
 # exclude thin leftmost wall if present; find runs of active columns and select largest foreground cluster by area
 xs=np.where(m.any(0))[0]
 if not len(xs):return None,None,None
 clusters=np.split(xs,np.where(np.diff(xs)>1)[0]+1);cl=max(clusters,key=lambda x:int(m[:,x].sum()));x0,x1=int(cl[0]),int(cl[-1]);seg=m[:,x0:x1+1];ys=np.where(seg.any(1))[0]
 if seg.sum()<8 or x1-x0>25:return None,None,None
 y0,y1=int(ys[0]),int(ys[-1]);s=seg[y0:y1+1];pix=b[y0:y1+1,x0:x1+1][s];return s,np.median(pix,axis=0),x1+8
# Learn from actual center fixtures only; different natural sequences and forced off-center positions used for evaluation.
templates=[];train=[]
for k,lv,ph in itertools.product((1,2,7),(4,8,12,16),(0,8,16,24)):
 for col in range(6) if k==1 else (0,):
  a,r=render(k,60,ph,col,0,lv);s,rgb,x=features(a,0)
  if s is None:continue
  lab={1:'fish',2:'bomb',7:'bonus'}[k];templates.append((lab,ph,col,s,rgb));train.append([lab,ph,col,lv,s.astype(int).tolist(),rgb.tolist()]);
  if lv==12 and (k!=1 or col in (0,4)):Image.fromarray(a).save(out/f'train_{lab}_{ph}_{col}.png')
(out/'templates.json').write_text(json.dumps(train,separators=(',',':')))

def distance(a,b):
 h=max(a.shape[0],b.shape[0]);w=max(a.shape[1],b.shape[1]);aa=np.zeros((h,w),bool);bb=aa.copy();aa[:a.shape[0],w-a.shape[1]:]=a;bb[:b.shape[0],w-b.shape[1]:]=b;return 1-np.count_nonzero(aa&bb)/max(1,np.count_nonzero(aa|bb))
def predict(im,j):
 s,rgb,x=features(im,j)
 if s is None:return dict(label='empty',color=None,phase=None,x=None,dist=None)
 scores=[(distance(s,t[3]),float(np.linalg.norm(rgb-t[4])),i) for i,t in enumerate(templates)]
 dist,cd,i=min(scores);lab,ph,col,_,_=templates[i]
 return dict(label=lab if dist<=.40 else 'unknown',color=col if lab=='fish' else None,phase=ph,dist=dist,x=x)

def transform(a,kind):
 if kind=='native':return a
 x=a.astype(float)
 if kind=='gray':x=np.repeat((x@np.array([.2126,.7152,.0722]))[:,:,None],3,axis=2)
 elif kind=='lowcontrast':x=128+(x-128)*.35
 elif kind=='dim':x=x*.40
 elif kind=='red_green_proxy':x=x@np.array([[.57,.43,0],[.43,.57,0],[0,.24,.76]]).T
 elif kind=='crt_proxy':
  im=Image.fromarray(a).filter(ImageFilter.GaussianBlur(.7));x=np.asarray(im).astype(float);x[1::2]*=.65
 elif kind=='halfres':return np.array(Image.fromarray(a).resize((80,114),Image.Resampling.BOX).resize((160,228),Image.Resampling.NEAREST))
 elif kind=='crop8':x[:,:8]=0;x[:,-8:]=0
 return np.clip(x,0,255).astype(np.uint8)
labels={0:'empty',1:'fish',2:'bomb',3:'fish',4:'effect',5:'effect',6:'bomb',7:'bonus',8:'bonus'};transforms=['native','gray','lowcontrast','dim','red_green_proxy','crt_proxy','halfres','crop8'];records=[];cm={t:collections.Counter() for t in transforms};colors=collections.Counter();phase_counts=collections.Counter();keeper=collections.Counter();gates=collections.Counter();fail_examples=[]
# independent evaluation set: one selected every 7 callbacks; all active lanes, score only actual visible object identity (passed objects are separate exclusion).
def evaluate(a,r,tag,transforms_here):
 if r[0]!=1:return
 for j in range(r[2]):
  true=labels[r[11+j]];p=int(r[15+j]);k=int(r[11+j]);
  if k not in (0,1,2,7):continue # effects/transit not classified by this shape-only oracle
  if k and not 12<=p<=108:continue # clipping separate from central classification
  for t in transforms_here:
   pr=predict(transform(a,t),j);cm[t][(true,pr['label'])]+=1
   if t=='native':
    if k==1 and pr['label']=='fish':colors[(int(r[19+j]),pr['color'])]+=1
    if k in (1,7):phase_counts[(int(r[70])&24,pr['phase'])]+=1
    records.append(dict(tag=tag,lane=j,true=true,position=p,pred=pr))
    if true!=pr['label'] and len(fail_examples)<24:
     fn=f'misclass_{len(fail_examples):02d}.png';Image.fromarray(a).save(out/fn);fail_examples.append([fn,tag,j,true,pr])
for file in sorted((root/'windows').glob('*/E1E/pixels_states.npz')):
 z=np.load(file);a=z['rgb'];r=z['ram'];
 for i in range(0,len(a),7):evaluate(a[i],r[i],f'natural:{file.parent.parent.name}:{i}',transforms)
# Off-center, all-lane forced holdout (not used as natural data).
for k,j,pos,ph in itertools.product((1,2,7),range(4),(12,34,91,108),(0,8,16,24)):
 col=(j+pos+ph)%6;a,r=render(k,pos,ph,col,j,level=20,gate=(1<<j),keeper=(j+1)%4);evaluate(a,r,f'forced:{k}:{j}:{pos}:{ph}',('native',))
c.close()
# Negative control: blank the actual object in held-out training capture; compare shape prediction.
a=np.array(Image.open(out/'train_bonus_0_0.png').convert('RGB'));p0=predict(a,0);b=a.copy();b[48:70,8:120]=np.median(b[48:70,126:130],axis=1)[:,None,:];p1=predict(b,0);Image.fromarray(b).save(out/'negative_blank.png');negative={'before':p0,'after':p1,'detected':p0['label']=='bonus' and p1['label']=='empty'}
# Actual title crop simulation, no physical claims.
a=np.array(Image.open(prior/'raw/visual_e1e/text_m0_v0_s0.png').convert('RGB'));title=[];sheet=Image.new('RGB',(480,228*2+32),(18,18,18));d=ImageDraw.Draw(sheet)
for i,crop in enumerate((0,2,4,6,8,12)):
 b=a.copy();
 if crop:b[:,:crop]=0;b[:,-crop:]=0
 # white title lower band; count visibly lost pixels vs native (not subjective legibility)
 m=(a[188:,:,:].min(2)>160);loss=int(m[:,:crop].sum()+m[:,-crop:].sum()) if crop else 0;title.append(dict(crop_each_side=crop,bright_pixels_removed_lower_band=loss));x=i%3*160;y=i//3*244;sheet.paste(Image.fromarray(b),(x,y));d.text((x+4,y+228),f'{crop}px per side',fill='white')
sheet.save(out/'title_crop_diagnostic.png')
res={'training_templates':len(templates),'confusion':{t:{f'{k[0]}->{k[1]}':v for k,v in m.items()} for t,m in cm.items()},'color_confusion':{f'{k[0]}->{k[1]}':v for k,v in colors.items()},'phase_confusion':{f'{k[0]}->{k[1]}':v for k,v in phase_counts.items()},'negative':negative,'title_crop':title,'examples':fail_examples,'limitations':'Central objects only, excludes passed/impact/terminal, mode and HUD OCR not implemented. Predictions from pixels only; fixtures for training, RAM after classification for labels. Transforms approximate, not hardware. Forced holdout combined with native counts, per-record source retained.'}
(out/'result.json').write_text(json.dumps(res,indent=2));(out/'records.json').write_text(json.dumps(records,separators=(',',':')));print(json.dumps({k:v for k,v in res.items() if k!='examples'},indent=2))
