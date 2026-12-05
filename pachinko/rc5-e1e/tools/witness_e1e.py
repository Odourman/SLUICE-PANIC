"""New randomized forced-state stress; never claim natural reachability."""
import pathlib,sys,random,ctypes as C,collections,hashlib,json,gzip,numpy as np,re,os
from stella_libretro import Core,mapping_for
root=pathlib.Path(__file__).resolve().parent.parent;so=sys.argv[1];out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);rom=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else root/'E1E.bin';control=len(sys.argv)>3
assert hashlib.sha256(rom.read_bytes()).hexdigest()=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b';c=Core(so,str(rom),out,0); m=mapping_for(c.desc); mem=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2)); sym={k:int(a,16)&127 for k,a in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',(root/'NTSC.sym').read_text(),re.M)};trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int
DT=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]); tmp=out/'trace.tmp';rng=random.Random(5202601128);hist=collections.Counter(); maxos=maxvb=0;minsp=255;reserve=0;last=None;records=[];fails=[];samples=collections.Counter();f=0; maxoswitness=None
for _ in range(8):c.run(set(),f);f+=1
def bcd(n):return [((n//100**j//10)%10)*16+(n//100**j)%10 for j in range(3)]
def num(o):return sum(((x>>4)*10+(x&15))*100**j for j,x in enumerate(mem[o:o+3]))
def put(d):
 for k,val in d.items():
  if isinstance(val,int):mem[sym[k]]=val
  else:mem[sym[k]:sym[k]+len(val)]=val

def tick(keys,label):
 global f,last,maxos,maxvb,minsp,reserve,maxoswitness
 assert trace(os.fsencode(tmp))==0;c.run({m[k] for k in keys},f);assert trace(None)==0;f+=1
 z=np.fromfile(tmp,dtype=DT); a=z['addr']&0x1fff;w=z['w']==1;vs=z[w&((a&0x1280)==0)&((a&63)==0)&((z['val']&2)!=0)]['cy'];iv=[]
 for v in vs:
  v=int(v)
  if last is not None and v>last:iv.append(v-last);hist[v-last]+=1
  last=v
 timers=z[w&(a==0x296)];poll=z[(~w)&(a==0x284)];ov=[];vb=[]
 for t in timers:
  q=poll[poll['cy']>t['cy']]
  if len(q):(ov if t['val']==35 else vb).append(int(q[0]['cy'])-int(t['cy']))
 if ov and max(ov)>maxos:
  maxos=max(ov);maxoswitness=[label,f,maxos];(out/'max_os.bus.gz').write_bytes(gzip.compress(tmp.read_bytes()))
 maxvb=max([maxvb]+vb);minsp=min(minsp,int(z['sp'].min()));reserve+=int((w&(a>=0xdb)&(a<=0xe7)).sum())
 if any(x!=19912 for x in iv): (out/f'bad_{f}.bus.gz').write_bytes(gzip.compress(tmp.read_bytes()));c.snapshot(f)
 return iv,ov,vb

def spec(d,keys):
 score=sum(((v>>4)*10+(v&15))*100**i for i,v in enumerate(d['score'])); best=sum(((v>>4)*10+(v&15))*100**i for i,v in enumerate(d['sessionBest'])); li=d['lives'];rem=d['roundN'];lv=d['level'];dirty=d['dirty'];gate=d['gates']^(1<<d['keeper'] if 'Fire' in keys else 0);mode=1
 for j,k in enumerate(d['kind']):
  if not k:continue
  op=bool(gate&(1<<j))
  if k==7:
   score=min(999999,score+250*op);continue
  correct=op==(k==1)
  if correct:score=min(999999,score+(100 if k==1 else 25))
  else:li-=1;dirty|=1
  rem-=1
  if rem==0:
   rem=8
   if not dirty&1:
    score=min(999999,score+500)
    if lv%4==0:li=min(3,li+1)
   dirty=0;lv=min(255,lv+1)
  if not correct:
   if li==0:mode=2
   break
 return [score,max(score,best),li,rem,lv,dirty,mode,gate]
def observed():return [num(8),num(88),mem[1],mem[6],mem[5],mem[7],mem[0],mem[4]]
def run(d,keys,label):
 put(d);want=spec(d,keys);v=tick(keys,label);got=observed();after=bytes(mem).hex();nxt=tick([],str(label)+' next');ok=want==got;timing=all(x==19912 for x in v[0]+nxt[0]);records.append(dict(label=label,pre=d,keys=keys,want=want,got=got,after=after,interval=v[0]+nxt[0],os=v[1]+nxt[1],vb=v[2]+nxt[2],ok=ok,timing=timing))
 if not ok or not timing:fails.append([label,ok,timing,want,got,v,nxt]);c.snapshot(f)

def gen(i):
 lv=rng.choice([4,5,6,7,8,9,12,13,14,252,254,255]);count=2+i%3;lanes=rng.sample(range(4),count);k=[0]*4
 for j in lanes:k[j]=rng.choice([1,2])
 if i%2==0:k[rng.choice(lanes)]=7
 p=rng.choice([0,1,99,99975,999749,999875,999975,999999]);bst=max(p,rng.choice([0,999999]));ph=rng.randrange(256);rem=rng.choice([1,2,3,4,8]);li=rng.randrange(1,4);flag=(128 if 7 in k or i%5==0 else 0)|(i%2);gate=rng.randrange(16);keeper=rng.randrange(4);keys=rng.choice([[],['Fire'],['Up'],['Down'],['Fire','Up'],['Fire','Down']]);d=dict(mode=1,variant=i%2,active=4,keeper=keeper,gates=gate,lives=li,level=lv,roundN=rem,dirty=flag,fireHeld=0,selectHeld=0,resetHeld=0,oldDir=0,moveDelay=0,phase=rng.randrange(5),motionPhase=ph,score=bcd(p),sessionBest=bcd(bst),kind=k,pos=[111 if x else 8 for x in k],delay=[rng.randrange(6) if x==1 else 100 for x in k],speed=1 if lv<(7 if i%2 else 11) else 2,spawnGap=100,hudValid=0,pose=rng.randrange(3),poseTimer=rng.randrange(1,10),flashLane=rng.randrange(4),flashTimer=rng.randrange(0,21),flashColor=rng.choice([0x1e,0x48]),bonusTimer=rng.randrange(31),snd0=rng.randrange(5),snd1=rng.randrange(1,30),priority=rng.randrange(1,9),rng=rng.randrange(1,256));samples[f'{count}_arrivals']+=1;samples[f'level_{lv}']+=1;return d,keys
if control:
 tick([],"warm preceding interval")
 cases=json.loads((root/'tools'/'sp_ver_011_cases.json').read_text());
 for item in cases:run(item['pre'],item['keys'],item['case'])
else:
 for i in range(240):
  d,keys=gen(i);run(d,keys,i)
  if i%200==0:print(i,len(fails),maxos,flush=True)
 tmp.unlink(missing_ok=True)
(out/'cases.json.gz').write_bytes(gzip.compress(json.dumps(records,separators=(',',':')).encode()));res=dict(info=c.info,control=control,cases=len(records),callbacks=f,raster=dict(hist),minsp=minsp,reserved=reserve,maxos=maxos,maxvb=maxvb,max_os_witness=maxoswitness,coverage=dict(samples),failures=fails);(out/'result.json').write_text(json.dumps(res,indent=2));print(json.dumps({k:v for k,v in res.items() if k!='failures'}), 'failures',len(fails),fails[:3],flush=True);c.close()
