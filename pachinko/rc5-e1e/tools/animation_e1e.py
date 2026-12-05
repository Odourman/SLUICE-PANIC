"""Explicit RAM-forced E1E impact showcase. Not natural gameplay. Captures actual native frames and audio."""
import pathlib,sys,hashlib,ctypes as C,collections,struct,subprocess,json,os,wave,re,gzip,itertools
import numpy as np
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent.parent;out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True);rom=root/'E1E.bin';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b';c=Core(str(root/'reference/health/cores/stella_closure.so'),str(rom),out,20000);ram=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2));sym={k:int(a,16)&127 for k,a in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',(root/'NTSC.sym').read_text(),re.M)};f=0;vid=None;cases=[];checks=[];rows=[];inp=open(out/'inputs.u16le','wb');trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int;tmp=out/'trace.tmp';dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);hist=collections.Counter();last=None;audio=collections.Counter()
def step(tag,keys=(),inject=None,snap=False):
 global f,vid,last
 if inject:
  for k,v in inject.items():
   if isinstance(v,int):ram[sym[k]]=v
   else:ram[sym[k]:sym[k]+len(v)]=v
 assert trace(os.fsencode(tmp))==0;c.run(set(keys),f);assert trace(None)==0;r=c.memory();z=np.fromfile(tmp,dtype=dt);a=z['addr']&0x1fff;w=z['w']==1;vs=z[w&((a&0x1280)==0)&((a&63)==0)&((z['val']&2)!=0)]['cy']
 for x in vs:
  x=int(x)
  if last is not None and x>last:hist[x-last]+=1
  last=x
 aw=[[int(q['cy']-z['cy'][0]),int(q['addr']&63),int(q['val'])] for q in z[w&((a&0x1280)==0)&((a&63)>=0x15)&((a&63)<=0x1a)]]
 for _,reg,val in aw:audio[str(reg)]+=1
 inp.write(struct.pack('<H',sum(1<<k for k in keys)));rows.append(dict(frame=f,tag=tag,keys=list(keys),fixture=inject,ram=r[:91].hex(),pixel=hashlib.sha256(c.pixels or b'').hexdigest(),audio=aw));
 if snap:c.snapshot(f)
 if c.pixels:
  if vid is None:vid=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr0','-s',f'{c.width}x{c.height}','-r','60','-i','-','-an','-c:v','libx264','-threads','1','-preset','ultrafast','-crf','18','-pix_fmt','yuv420p',str(out/'silent.mp4')],stdin=subprocess.PIPE)
  vid.stdin.write(c.pixels if c.pitch==c.width*4 else b''.join(c.pixels[y*c.pitch:y*c.pitch+c.width*4] for y in range(c.height)))
 f+=1;return r
for _ in range(8):step('boot')
for v,lane,typ in itertools.product((0,1),range(4),('fish_closed','bomb_closed','bomb_open','bonus_open')):
 kinds=[0]*4;kinds[lane]=1 if typ=='fish_closed' else 7 if typ=='bonus_open' else 2;pos=[8]*4;pos[lane]=111;delay=[100]*4;delay[lane]=0;gates=(1<<lane) if typ in ('bomb_open','bonus_open') else 0
 d=dict(mode=1,variant=v,active=4,keeper=lane,gates=gates,lives=2,level=16,roundN=8,dirty=128 if typ=='bonus_open' else 0,fireHeld=0,selectHeld=0,resetHeld=0,oldDir=0,moveDelay=0,phase=0,motionPhase=0,score=[0,0,0],sessionBest=[0,0,0],kind=kinds,pos=pos,delay=delay,speed=2,spawnGap=100,hudValid=0,pose=0,poseTimer=0,flashTimer=0,flashLane=0,flashColor=0,bonusTimer=0,snd0=0,snd1=0,priority=0,rng=167,errorKind=0)
 tag=f'{v}:{lane}:{typ}';start=f;r=step(tag,d and (),d,True);want={'fish_closed':(1,5,0),'bomb_closed':(2,4,25),'bomb_open':(1,6,0),'bonus_open':(2,8,250)}[typ];sc=sum(((x>>4)*10+(x&15))*100**i for i,x in enumerate(r[8:11]));got=(r[1],r[11+lane],sc);checks.append([tag,'judgement',got,list(want),got==want]);seq=[]
 for i in range(24):
  q=step(tag+':follow',snap=i in (0,1,3,5,7,10,14,20));seq.append([i,q[11+lane],q[15+lane],q[19+lane],q[1]])
 if typ=='bomb_open':checks.append([tag,'transit positions',sorted({x[2] for x in seq}),[116,120,124],all(n in {x[2] for x in seq} for n in (116,120,124))])
 cases.append(dict(tag=tag,start=start,end=f-1,states=seq))
# Terminal fish/bomb loss, each variant, exact 96-video-frame collapse, retained final score.
for v,typ in itertools.product((0,1),('fish_closed','bomb_open')):
 lane=3;kinds=[0]*4;kinds[lane]=1 if typ=='fish_closed' else 2;pos=[8]*4;pos[lane]=111;delay=[100]*4;delay[lane]=0;d=dict(mode=1,variant=v,active=4,keeper=lane,gates=8 if typ=='bomb_open' else 0,lives=1,level=255,roundN=8,dirty=0,fireHeld=0,selectHeld=0,resetHeld=0,oldDir=0,moveDelay=0,phase=0,motionPhase=0,score=[0x99,0x99,0x99],sessionBest=[0x99,0x99,0x99],kind=kinds,pos=pos,delay=delay,speed=2,spawnGap=100,hudValid=0,pose=0,poseTimer=0,flashTimer=0,flashLane=0,flashColor=0,bonusTimer=0,snd0=0,snd1=0,priority=0,rng=167,errorKind=0)
 tag=f'terminal:{v}:{typ}';start=f;r=step(tag,(),d,True);timers=[r[32]];retained=True
 for i in range(110):
  r=step(tag+':follow',snap=i in (0,5,20,40,60,90,95,96,109));timers.append(r[32]);retained&=r[0]==2 and r[1]==0 and r[8:11]==bytes([0x99]*3)
 checks.append([tag,'96 frames and stable score',sum(x>0 for x in timers),96,sum(x>0 for x in timers)==96 and retained]);cases.append(dict(tag=tag,start=start,end=f-1,timers=timers))
c.close();inp.close();tmp.unlink(missing_ok=True);vid.stdin.close();assert vid.wait()==0;subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(out/'silent.mp4'),'-i',str(out/'tia_audio.wav'),'-c:v','copy','-c:a','aac',str(out/'gameplay.mp4')],check=True);(out/'silent.mp4').unlink();
with gzip.open(out/'rows.json.gz','wt') as w:json.dump(rows,w,separators=(',',':'))
res=dict(info=c.info,frames=f,cases=cases,checks=checks,raster=dict(hist),audio_register_writes=dict(audio),failures=[x for x in checks if not x[-1]],classification='RAM-forced diagnostic; actual emulator output; not natural reachability');(out/'result.json').write_text(json.dumps(res,indent=2));print('DONE animation',f,len(checks),len(res['failures']),res['failures'][:8],hist,flush=True)
