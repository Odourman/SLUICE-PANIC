"""New E1 forced LFSR/spawn eligibility tests, not natural frame counts."""
import sys,pathlib,hashlib,ctypes as C,re,itertools,collections,json,gzip
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent.parent;out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);c=Core(sys.argv[1],str(root/'SLUICE_PANIC_RC5_E1_NTSC.bin'),out,0);assert c.info['rom_sha256']=='698711fbbb8f2a0c71fe86464890d3be35cba312e1df4cdff7653a6adb71bec4';mem=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2));sym={k:int(a,16)&127 for k,a in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',(root/'NTSC.sym').read_text(),re.M)};f=0;rec=[];fails=[];stats=collections.Counter();
for i in range(8):c.run(set(),f);f+=1

def inject(**kw):
 global f
 d=dict(mode=1,variant=1,active=4,keeper=0,gates=0,lives=3,level=7,roundN=8,dirty=0,fireHeld=0,selectHeld=0,resetHeld=0,oldDir=0,moveDelay=0,phase=0,motionPhase=0,score=[0,0,0],sessionBest=[0,0,0],kind=[0,0,0,0],pos=[8]*4,delay=[0,100,100,100],speed=2,spawnGap=0,hudValid=0,pose=0,poseTimer=0,flashTimer=0,bonusTimer=0,snd0=0,snd1=0,priority=0,rng=167);d.update(kw)
 for k,v in d.items():
  if isinstance(v,int):mem[sym[k]]=v
  else:mem[sym[k]:sym[k]+len(v)]=v
 c.run(set(),f);f+=1;return bytes(mem)
for lv,flag,seed in itertools.product((3,4,7,255),(0,1,128,129),range(1,256)):
 new=(seed>>1)^(0xb8 if seed&1 else 0);want=7 if lv>=4 and not flag&128 and new%16==0 else 1+new%2;r=inject(level=lv,dirty=flag,rng=seed,speed=1 if lv<7 else 2);color=(new>>1)&7;color=color if color<6 else color-6;ok=(r[11]==want and r[23]==new and r[7]==(flag|128 if want==7 else flag) and r[6]==8 and r[1]==3 and r[8:11]==b'\x00'*3 and (want!=1 or r[19]==color));key=f'{lv}:{flag}:{r[11]}';stats[key]+=1;item=[lv,flag,seed,new,want,r[11],r[23],r[7],r[19],ok];rec.append(item)
 if not ok:fails.append(item)
# Cross-round extant guard, all seeds which would otherwise spawn bonus, both moving and passed octopus.
for seed in range(1,256):
 new=(seed>>1)^(0xb8 if seed&1 else 0)
 if new%16:continue
 for extant in (7,8):
  r=inject(rng=seed,dirty=0,kind=[0,extant,0,0],pos=[8,50,8,8]);ok=r[11] in (1,2) and r[12]==extant and not r[7]&128;rec.append(['extant',seed,extant,r[11],r[12],r[7],ok]);stats['extant']+=1
  if not ok:fails.append(rec[-1])
# Cross-level bonus retained and dirty bit clears, then no extra bonus while object still present.
for lv in (4,7,252,255):
 r=inject(level=lv,roundN=1,dirty=128,gates=1,kind=[1,7,0,0],pos=[111,50,8,8],delay=[0,100,100,100],spawnGap=100,speed=1 if lv<7 else 2);ok=r[6]==8 and r[5]==min(255,lv+1) and r[7]==0 and r[12]==7 and r[8:11]==bytes([0,6,0]);rec.append(['round-cross',lv,r[:32].hex(),ok]);stats['round_cross']+=1
 if not ok:fails.append(rec[-1])
c.close();(out/'cases.json.gz').write_bytes(gzip.compress(json.dumps(rec,separators=(',',':')).encode()));(out/'result.json').write_text(json.dumps(dict(info=c.info,callbacks=f,cases=len(rec),counts=dict(stats),failures=fails),indent=2));print('cases',len(rec),'fails',len(fails),fails[:5],flush=True)
