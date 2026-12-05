"""New focused RAM-forced audio priority/animation diagnostics; exact ROMs; no reachability claim."""
import pathlib,sys,hashlib,ctypes as C,re,json,collections,itertools,gzip,os,wave
import numpy as np
from PIL import Image,ImageDraw
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent;prior=root.parent/'prior';variant=sys.argv[1];out=root/'audio_animation'/variant;out.mkdir(parents=True,exist_ok=True);rom=prior/(variant+'.bin');sha=hashlib.sha256(rom.read_bytes()).hexdigest();assert sha=={'E1E':'8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b','E1D':'37254135026e805cc74bf8e66bfb513312f929e23054eb8e00e55a7ba62c4a28'}[variant];so=prior/'reference/health/cores/stella_closure.so';c=Core(str(so),str(rom),out,20000);ram=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2));sym={k:int(a,16)&127 for k,a in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',(prior/'NTSC.sym').read_text(),re.M)};f=0;trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int;dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);tmp=out/'bus.tmp';rows=[];cases=[];last=None;hist=collections.Counter();bus=removed=0;minsp=255;length=[0,8,8,12,30,22,18,20,20,96];freq=[0,5,13,9,3,1,8,24,18,30];ctrl=[0,4,4,4,4,4,12,8,8,8];anim=[]
def base(**kw):
 d=dict(mode=1,variant=1,active=4,keeper=1,gates=0,lives=3,level=12,roundN=8,dirty=0,fireHeld=0,selectHeld=0,resetHeld=0,oldDir=0,moveDelay=0,phase=0,motionPhase=0,score=[0,0,0],sessionBest=[0,0,0],kind=[0]*4,pos=[8]*4,delay=[100]*4,speed=2,spawnGap=100,hudValid=0,pose=0,poseTimer=0,flashTimer=0,flashLane=0,flashColor=0,bonusTimer=0,snd0=0,snd1=0,priority=0,rng=167,errorKind=0);d.update(kw);return d

def step(tag,keys=(),fixture=None):
 global f,last,bus,removed,minsp
 if fixture:
  for k,v in fixture.items():
   if isinstance(v,int):ram[sym[k]]=v
   else:ram[sym[k]:sym[k]+len(v)]=v
 assert trace(os.fsencode(tmp))==0;c.run(set(keys),f);assert trace(None)==0;r=c.memory();z=np.fromfile(tmp,dtype=dt);a=z['addr']&0x1fff;w=z['w']==1;iv=[]
 for x in z[w&((a&0x1280)==0)&((a&63)==0)&((z['val']&2)!=0)]['cy']:
  x=int(x)
  if last is not None and x>last:iv.append(x-last);hist[x-last]+=1
  last=x
 aw=[[int(q['cy']-z['cy'][0]),int(q['addr']&63),int(q['val'])] for q in z[w&((a&0x1280)==0)&((a&63)>=0x15)&((a&63)<=0x1a)]];bus+=len(z);minsp=min(minsp,int(z['sp'].min()))
 for bank,rs in {1:[(0x152a,0x1545),(0x155e,0x1565),(0x1950,0x1982)],2:[(0x12bf,0x12e7)],3:[(0x1000,0x1185)]}.items():
  for lo,hi in rs:removed+=int(((z['bank']==bank)&(a>=lo)&(a<hi)).sum())
 rgb=np.frombuffer(c.pixels,dtype=np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3][:,:,::-1].copy();row=dict(f=f,tag=tag,keys=list(keys),fixture=fixture,ram=r[:91].hex(),pixel=hashlib.sha256(c.pixels).hexdigest(),raster=iv,audio=aw);rows.append(row);f+=1;return r,aw,rgb
for i in range(8):step('boot')
# Event priority expected from EventSound and CountOutcome, both channels. Existing priority injected deliberately (some combinations are not naturally reachable).
events={1:dict(kind=[1,0,0,0],gates=1),2:dict(kind=[2,0,0,0]),3:dict(kind=[1,0,0,0],gates=1,roundN=1,dirty=1),4:dict(kind=[1,0,0,0],gates=1,roundN=1),5:dict(kind=[1,0,0,0],gates=1,roundN=1,lives=2),6:dict(kind=[7,0,0,0],gates=1,dirty=128),7:dict(kind=[1,0,0,0],lives=2),8:dict(kind=[2,0,0,0],gates=1,lives=2),9:dict(kind=[2,0,0,0],gates=1,lives=1)}
for ev,priorp in itertools.product(range(1,10),range(10)):
 for dur in ([0] if priorp==0 else [1,12]):
  # Independent ch0: FIRE toggles unrelated keeper lane 1, which cannot change lane0 verdict.
  d=base(pos=[111,8,8,8],priority=priorp,snd1=dur,**events[ev]);r,aw,rgb=step(f'priority:{ev}:{priorp}:{dur}',(0,),d);pp=priorp if dur>1 else 0;want=max(pp,ev);accepted=ev>=pp;wantlen=length[ev] if accepted else dur-1;writes=[(a,v) for _,a,v in aw];ch1=[v for a,v in writes if a==0x16];lastvals={a:v for a,v in writes};ok=(r[sym['priority']]==want and r[sym['snd1']]==wantlen and lastvals.get(0x15)==4 and lastvals.get(0x19)==5 and (lastvals.get(0x16)==ctrl[ev] and lastvals.get(0x17)==freq[ev] and lastvals.get(0x1a)==9 if accepted else not ch1));cases.append(dict(event=ev,old=priorp,old_timer=dur,expected_priority=want,actual_priority=r[sym['priority']],expected_timer=wantlen,actual_timer=r[sym['snd1']],accepted=accepted,writes=writes,ok=bool(ok)))
# Multi-event order: correct fish, correct bomb, bonus and mandatory dirty/clean/extralife combinations; derive expected maximum priority over ordered verdicts.
for pattern in itertools.permutations((1,2,7),3):
 for roundn in (1,2,8):
  k=list(pattern)+[0];g=sum(1<<j for j,x in enumerate(k) if x in (1,7));d=base(keeper=3,kind=k,pos=[111]*3+[8],gates=g,roundN=roundn,lives=2,dirty=128);r,aw,_=step(f'mixed:{pattern}:{roundn}',(0,),d);want=6;got=r[sym['priority']];cases.append(dict(event='mixed',pattern=pattern,roundn=roundn,expected_priority=want,actual_priority=got,ok=got==want,writes=aw))
# Full animations in all lanes in both modes. Actual captures every frame; no synthesized graphics.
for mode,lane,typ in itertools.product((0,1),range(4),('fish_closed','bomb_closed','bomb_open','bonus_open','terminal')):
 k=[0]*4;k[lane]=1 if typ in ('fish_closed','terminal') else 7 if typ=='bonus_open' else 2;p=[8]*4;p[lane]=111;g=(1<<lane) if typ in ('bomb_open','bonus_open') else 0;d=base(variant=mode,keeper=(lane+1)%4,kind=k,pos=p,gates=g,lives=1 if typ=='terminal' else 2,dirty=128 if typ=='bonus_open' else 0,level=255 if typ=='terminal' else 12,score=[0x99]*3 if typ=='terminal' else [0]*3,sessionBest=[0x99]*3 if typ=='terminal' else [0]*3);tag=f'{mode}_{lane}_{typ}';frames=[];states=[];start=f
 for i in range(110 if typ=='terminal' else 28):
  r,aw,img=step('animation:'+tag,(4,) if i==4 and typ!='terminal' else (),d if i==0 else None);frames.append(img);states.append([r[11+lane],r[15+lane],r[19+lane],r[32],r[70],r[1],r[sym['priority']],r[sym['snd1']]])
 # retain exact pixels + state for every fixture (compressed native arrays); selected GIF and contact sheet from actual images.
 np.savez_compressed(out/(tag+'.npz'),rgb=np.stack(frames),state=np.array(states,dtype=np.uint8));ok=(sum(x[3]>0 for x in states)==96 and all(x[5]==0 for x in states)) if typ=='terminal' else all(x[5]==(1 if typ in ('fish_closed','bomb_open') else 2) for x in states)
 if typ=='bomb_open':ok=ok and all(n in [x[1] for x in states] for n in (112,116,120,124))
 if typ=='bomb_closed':ok=ok and len({x[2] for x in states if x[0]==4})==7
 if typ=='fish_closed':ok=ok and len({x[2] for x in states if x[0]==5})==15
 anim.append(dict(tag=tag,start=start,frames=len(frames),state=states,ok=bool(ok)))
 if variant=='E1E' and mode==1 and lane==0:
  ims=[Image.fromarray(a).resize((320,456),Image.Resampling.NEAREST) for a in frames];ims[0].save(out/(typ+'.gif'),save_all=True,append_images=ims[1:],duration=17,loop=0,disposal=2,optimize=False)
  stepn=1 if len(frames)<30 else 4;sel=list(range(0,len(frames),stepn));sheet=Image.new('RGB',(5*160,((len(sel)+4)//5)*244),(25,25,25));dr=ImageDraw.Draw(sheet)
  for j,i in enumerate(sel):x=j%5*160;y=j//5*244;sheet.paste(Image.fromarray(frames[i]),(x,y));dr.text((x+3,y+228),f'frame {i} tick {states[i][2]}',fill='white')
  sheet.save(out/(typ+'_contact.png'))
# RESET at exact before judgement, during effect, and collapse. Expected priority3, start lives, preserved best, ch0 mute. SELECT from gameover intentionally returns title.
life=[]
for kind,mode,timer in [(1,1,0),(5,1,10),(4,1,0),(6,1,10),(5,2,70),(5,2,1)]:
 d=base(mode=mode,kind=[kind,0,0,0],pos=[111,8,8,8],delay=[10,100,100,100],flashTimer=timer,lives=0 if mode==2 else 1,snd1=12,priority=8 if mode==1 else 9,sessionBest=[0x50,0x12,0],score=[0x25,0,0]);r,aw,_=step('interrupt_reset',(3,0,2),d);ok=r[0]==1 and r[1]==3 and r[8:11]==bytes(3) and r[88:91]==bytes([0x50,0x12,0]) and r[sym['priority']]==3 and r[sym['snd1']]==12 and r[sym['snd0']]==0;life.append(dict(kind=kind,mode=mode,timer=timer,ok=bool(ok),ram=r[:91].hex(),writes=aw))
 # Release and check event timer expires; no forced writes on follow-up (but new spawn may occur; no outcomes within 20 frames).
 for i in range(20):rr,aa,_=step('interrupt_follow')
 life[-1]['timer_cleared']=rr[sym['priority']]==0 and rr[sym['snd1']]==0
c.close();tmp.unlink(missing_ok=True);(out/'rows.json.gz').write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode()));
with wave.open(str(out/'tia_audio.wav'),'rb') as w:pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('int32');audio=dict(rate=w.getframerate(),channels=w.getnchannels(),values=len(pcm),peak=int(abs(pcm).max()),clipping=int((abs(pcm)>=32767).sum()),sha256=hashlib.sha256(pcm.astype('<i2').tobytes()).hexdigest())
res=dict(info=c.info,callbacks=f,priority_cases=cases,priority_failures=[x for x in cases if not x['ok']],animation_cases=anim,animation_failures=[x['tag'] for x in anim if not x['ok']],lifecycle=life,raster=dict(hist),bus_events=bus,removed=removed,minsp=minsp,pcm=audio,scope='Explicit forced RAM diagnostics. Existing priorities may include unreachable active state. No natural reachability inference; animation checks state/tick and retain actual frame pixels. Cold boot partial separate.')
(out/'result.json').write_text(json.dumps(res,indent=2));print('DONE',variant,f,'priority',len(cases),len(res['priority_failures']),'anim',len(anim),res['animation_failures'],'lifecycle',[(x['ok'],x['timer_cleared']) for x in life],hist,audio,flush=True);print('failures',res['priority_failures'][:4],flush=True)
