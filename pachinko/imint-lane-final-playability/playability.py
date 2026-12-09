"""I_MINT_LANE bounded diagnostic. Fixtures train shapes; natural decisions use visible images only."""
import pathlib,hashlib,sys,json,ctypes as C,collections,functools,random,gzip,struct,subprocess,wave,itertools
import numpy as np
from PIL import Image,ImageDraw
from stella_libretro import Core
P=pathlib.Path(__file__).resolve().parent; ROM=P/'FISH_SLUICE_I_MINT_LANE_NTSC.bin'; SHA='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'; assert hashlib.sha256(ROM.read_bytes()).hexdigest()==SHA
SO=P.parent/'verification/health/core/stella_closure.so'; assert hashlib.sha256(SO.read_bytes()).hexdigest()=='33010108ad251e51ccea94089bfa5d94753acc6453f92db8b5e9c8126cf15fdd'
SYM={x[0]:int(x[1],16)&127 for line in (P/'NTSC_bank0.sym').read_text().splitlines() if len(x:=line.split())>1 and len(x[1])==4 and all(k in '0123456789abcdefABCDEF' for k in x[1])}
LAB={0:'empty',1:'fish',2:'bomb',7:'bonus'}
LUMA=np.array([.2126,.7152,.0722]);
def rgb(c):return np.frombuffer(c.pixels,dtype=np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3][:,:,::-1].copy()
def features(im,j):
 a=im[48+40*j:70+40*j].astype(np.int16);ref=np.median(a[:,126:130],axis=1);b=a[:,8:120];delta=np.max(np.abs(b-ref[:,None,:]),axis=2);m=delta>12
 xs=np.where(m.any(0))[0]
 if not len(xs):return None,None,None
 clusters=np.split(xs,np.where(np.diff(xs)>1)[0]+1);cl=max(clusters,key=lambda x:int(m[:,x].sum()));x0,x1=int(cl[0]),int(cl[-1]);seg=m[:,x0:x1+1];ys=np.where(seg.any(1))[0]
 if seg.sum()<8 or x1-x0>25:return None,None,None
 y0,y1=int(ys[0]),int(ys[-1]);s=seg[y0:y1+1];pix=b[y0:y1+1,x0:x1+1][s];return s,np.median(pix,axis=0),x1+8

def distance(a,b):
 h=max(a.shape[0],b.shape[0]);w=max(a.shape[1],b.shape[1]);aa=np.zeros((h,w),bool);bb=aa.copy();aa[:a.shape[0],w-a.shape[1]:]=a;bb[:b.shape[0],w-b.shape[1]:]=b;return 1-np.count_nonzero(aa&bb)/max(1,np.count_nonzero(aa|bb))
def state_score(r,o=8):return sum(((x>>4)*10+(x&15))*100**i for i,x in enumerate(r[o:o+3]))
def fixture(c,mem,f,**kw):
 d=dict(mode=1,variant=1,active=4,keeper=2,gates=15,lives=3,level=12,roundN=8,dirty=0,fireHeld=0,selectHeld=0,resetHeld=0,oldDir=0,moveDelay=0,phase=5,motionPhase=0,score=[0,0,0],sessionBest=[0,0,0],kind=[0]*4,pos=[8]*4,delay=[100]*4,speed=2,spawnGap=100,hudValid=0,pose=0,poseTimer=10,flashTimer=0,bonusTimer=0,snd0=0,snd1=0,priority=0,rng=167,errorKind=0);d.update(kw)
 for k,v in d.items():
  if isinstance(v,int):mem[SYM[k]]=v
  else:mem[SYM[k]:SYM[k]+len(v)]=v
 c.run(set(),f);return rgb(c)
def calibrate():
 out=P/'visual';out.mkdir(exist_ok=True);c=Core(str(SO),str(ROM),out,0);mem=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2));f=0
 for _ in range(8):c.run(set(),f);f+=1
 title=rgb(c);Image.fromarray(title).save(out/'title.png')
 samples=[];training=[];blank={};imgs=[]
 # Four representative water palettes (exact sources select these by level); all six fish colors and three phases.
 for lv in (4,8,12,16):
  blank[lv]=fixture(c,mem,f,level=lv);f+=1
  for k,col,ph in [(1,x,y) for x in range(6) for y in (0,8,16)]+[(k,0,y) for k in (2,7) for y in (0,8,16)]:
   im=fixture(c,mem,f,level=lv,kind=[k,0,0,0],pos=[60,8,8,8],delay=[col,100,100,100],motionPhase=ph);f+=1
   s,color,x=features(im,0); assert s is not None,(lv,k,col,ph)
   training.append([LAB[k],s.astype(int).tolist()]);crop=im[48:70,8:120];base=blank[lv][48:70,8:120];mask=np.any(crop!=base,axis=2);delta=np.abs(crop.astype(float)@LUMA-base.astype(float)@LUMA);rgbd=np.linalg.norm(crop.astype(float)-base.astype(float),axis=2)
   samples.append(dict(level=lv,kind=LAB[k],color=col,phase=ph,area=int(mask.sum()),mean_luma=float(delta[mask].mean()),min_luma=float(delta[mask].min()),mean_rgb=float(rgbd[mask].mean()),object_rgb=color.tolist(),water_rgb=np.median(base[:,60:90],axis=(0,1)).tolist()))
   if ph==0:imgs.append((f'L{lv} {LAB[k]} {col}',im))
 # Current screenshot evidence for HUD/BEST and local red collision (forced, not natural).
 im=fixture(c,mem,f,level=16,mode=2,lives=0,score=[0x75,0x32,0x01],sessionBest=[0x99,0x99,0x09]);f+=1;Image.fromarray(im).save(out/'gameover_best.png')
 im=fixture(c,mem,f,level=12,kind=[5,0,0,0],pos=[112,8,8,8],delay=[14,100,100,100],gates=0,flashLane=0,flashTimer=14,flashColor=0x48);f+=1;Image.fromarray(im).save(out/'red_hit_fixture.png')
 c.close();(out/'templates.json').write_text(json.dumps(training));(out/'contrast.json').write_text(json.dumps(samples,indent=2));sheet=Image.new('RGB',(160*8,248*4),(20,20,20));d=ImageDraw.Draw(sheet)
 for i,(tag,im) in enumerate(imgs):x=i%8*160;y=i//8*248;sheet.paste(Image.fromarray(im),(x,y));d.text((x+3,y+229),tag,fill='white')
 sheet.save(out/'palette_contact.png')
 crop=[];sheet=Image.new('RGB',(480,488),(20,20,20));d=ImageDraw.Draw(sheet);mask=title[156:176].min(2)>160
 for i,n in enumerate((0,2,4,6,8,12)):
  a=title.copy();lost=int(mask[:,:n].sum()+mask[:,-n:].sum()) if n else 0
  if n:a[:,:n]=0;a[:,-n:]=0
  crop.append(dict(each_side=n,lost=lost,total=int(mask.sum()),percent=100*lost/max(1,mask.sum())));x=i%3*160;y=i//3*244;sheet.paste(Image.fromarray(a),(x,y));d.text((x+3,y+228),f'{n}px each; lost {lost}',fill='white')
 sheet.save(out/'title_crop.png');(out/'crop.json').write_text(json.dumps(crop,indent=2));print('CALIBRATION',len(samples),'min fish',min(x['mean_luma'] for x in samples if x['kind']=='fish'),'crop',crop,flush=True)

def classifier():
 t=json.loads((P/'visual/templates.json').read_text());unique={}
 for lab,m in t:
  a=np.array(m,dtype=bool);unique[(lab,a.shape,a.tobytes())]=(lab,a)
 tm=list(unique.values())
 @functools.lru_cache(maxsize=8192)
 def predict(shape,raw):
  a=np.frombuffer(raw,dtype=bool).reshape(shape);dist,lab=min((distance(a,m),l) for l,m in tm);return lab if dist<=.40 else 'unknown'
 def observe(im):
  keep=[];gates=[];objects=[];labels=[];active=[]
  for j in range(4):
   a=im[48+40*j:70+40*j].astype(np.int16);ref=np.median(a[:,126:130],axis=1);white=(a[:,135:147].min(2)>160)&((a[:,135:147].max(2)-a[:,135:147].min(2))<12)
   if white.sum()>12:keep.append(j)
   water=bool(np.median(ref.max(1)-ref.min(1))>12);active.append(water)
   gates.append(not(np.count_nonzero(np.max(np.abs(a[:,120:124]-ref[:,None]),axis=2)>12)>55))
   s,col,x=features(im,j);lab='empty' if s is None else predict(s.shape,s.tobytes());labels.append(lab)
   if water and lab in ('fish','bomb','bonus'):objects.append((x,j,lab))
  return keep,gates,objects,labels,active
 return observe

def play(variant,delay,interval,n,miss=.05):
 out=P/'sessions'/f'{variant}_{delay}_{interval}';out.mkdir(parents=True,exist_ok=True);c=Core(str(SO),str(ROM),out,0);observe=classifier();history=collections.deque(maxlen=delay+1);audit=collections.deque(maxlen=delay+1);inputs=[];conf=collections.Counter();counts=collections.Counter();events=[];previous=None;mx=ms=0;laststart=-500;actions=[];rng=random.Random(49200+variant);raw=gzip.open(out/'states.bin.gz','wb');seen=set();loss_records=[]
 for f in range(n):
  keys=set();ob=None;reason='idle';obsf=None
  if f==20 and variant:keys={2};reason='fixed select'
  elif f==40:keys={0};reason='fixed start';laststart=f
  elif f>40 and f%interval==0 and len(history)==delay+1:
   # Old visible image only, previous input history models motor feedback, no hidden state.
   obsf,im=history[0];ob=observe(im);keep,gates,objects,labels,active=ob;gates=list(gates)
   if len(keep)!=1 or not any(active):
    if f-laststart>=140 and not any(active):keys={0};laststart=f;reason='visible nonplay restart'
   else:
    k=keep[0];num=sum(active)
    if num not in (2,3,4):num=4
    # Own previously issued single-frame actions after delayed observation. FIRE precedes motion.
    for af,b in actions:
     if af<=obsf:continue
     if b==0:gates[k]=not gates[k]
     elif b==4:k=max(0,k-1)
     elif b==5:k=min(num-1,k+1)
    q=[(x,j,l) for x,j,l in objects if l!='bonus' and gates[j]!=(l=='fish')]
    if not q:q=[(x,j,l) for x,j,l in objects if l=='bonus' and not gates[j]]
    if q:
     x,j,l=max(q);keys={0 if j==k else 4 if j<k else 5};reason=f'{l}:{j}:x{x}'
     if rng.random()<miss:keys=set();reason='missed press';counts['missed']+=1
  # Separate after-decision audit; never feeds decisions, controller state, or future actions.
  if ob is not None and audit and audit[0][1][0]==1:
   s=audit[0][1];keep,gates,objects,labels,active=ob;counts['decisions_audited']+=1;counts['keeper_correct']+=int(keep==[s[3]])
   for j in range(s[2]):
    counts['gate_comparisons']+=1;counts['gate_correct']+=int(gates[j]==bool(s[4]&(1<<j)))
    if s[11+j] in LAB and (s[11+j]==0 or 12<=s[15+j]<=108):conf[(LAB[s[11+j]],labels[j])]+=1
  if len(keys)==1 and next(iter(keys)) in (0,4,5):actions.append((f,next(iter(keys))))
  actions=[x for x in actions if x[0]>=f-delay-2];mask=sum(1<<j for j in keys);inputs.append(mask)
  c.run(keys,f);r=c.memory();raw.write(struct.pack('<H',mask)+r);im=rgb(c);history.append((f,im));audit.append((f,r));counts['active']+=int(r[0]==1);mx=max(mx,r[5]);ms=max(ms,state_score(r));counts['presses']+=bool(keys)
  if previous:
   if previous[0]==1 and r[1]<previous[1]:
    counts['losses']+=1;loss_records.append(dict(frame=f,level=r[5],before=previous[:91].hex(),after=r[:91].hex(),last_actions=inputs[max(0,f-48):f+1],decision=reason,observed_frame=obsf));
    if len(loss_records)<=3:Image.fromarray(im).save(out/f'loss_{f}.png')
   if previous[0]!=1 and r[0]==1:counts['starts']+=1
   if previous[0]==1 and r[0]==2:counts['gameover']+=1
   if previous[0]==1 and r[1]>previous[1]:counts['extra_lives']+=1
   for j in range(r[2]):
    if previous[11+j]==7 and r[11+j]==8:counts['bonus']+=1
   if r[5]!=previous[5] and r[0]==1:events.append([f,'level',r[5]])
  if f%600==0:Image.fromarray(im).save(out/f'frame_{f}.png')
  previous=r
 raw.close();c.close();(out/'inputs.u16le').write_bytes(np.array(inputs,dtype='<u2').tobytes());res=dict(info=c.info,variant=variant,delay_frames=delay,action_interval=interval,miss_probability=miss,seed=49200+variant,callbacks=n,counts=dict(counts),max_level=mx,max_score=ms,confusion={f'{a}->{b}':v for (a,b),v in conf.items()},losses=loss_records,events=events,scope='synthetic visible-only; one-frame pulse, delayed visible observation and own issued actions, no future RNG/RAM decision. audit only after action chosen. Not human acceptance.');(out/'result.json').write_text(json.dumps(res,indent=2));print(variant,delay,interval,counts,mx,ms,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='calibrate':calibrate()
 else:play(*map(int,sys.argv[1:5]))
