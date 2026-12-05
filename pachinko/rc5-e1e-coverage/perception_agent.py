"""Image-only controller decisions; separate post-decision RAM audit. New short perception profiles, not humans."""
import pathlib,sys,hashlib,collections,json,random,gzip,struct,subprocess,functools
import numpy as np
from PIL import Image,ImageFilter
from stella_libretro import Core
root=pathlib.Path(__file__).parent;prior=root.parent/'prior';profile=sys.argv[1];out=root/'perception'/profile;out.mkdir(parents=True,exist_ok=True);rom=prior/'E1E.bin';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b';so=prior/'reference/health/cores/stella_closure.so'
# Read the previously qualified pixel functions without executing its fixture generator.
import ast
src=ast.parse((root/'visual_lab.py').read_text());code=ast.Module(body=[x for x in src.body if isinstance(x,ast.FunctionDef) and x.name in ('features','distance','transform')],type_ignores=[]);exec(compile(code,'visual_lab.py','exec'))
train=json.loads((root/'visual/templates.json').read_text());temps={}
for label,phase,col,lv,m,rgb in train:
 a=np.array(m,dtype=bool);temps[(label,a.shape,a.tobytes())]=(label,a)
templates=list(temps.values());
@functools.lru_cache(maxsize=4096)
def classify(shape,raw):
 s=np.frombuffer(raw,dtype=bool).reshape(shape);dist,lab=min((distance(s,m),l) for l,m in templates);return lab if dist<=.40 else 'unknown'
def observe(im):
 keep=[];gates=[];objects=[];seen=[];water=0
 if im is None:return [],[],[],[]
 for j in range(4):
  a=im[48+40*j:70+40*j].astype(np.int16);ref=np.median(a[:,126:130],axis=1);white=(a[:,135:147].min(2)>160)&((a[:,135:147].max(2)-a[:,135:147].min(2))<12)
  if white.sum()>12:keep.append(j)
  gates.append(np.count_nonzero(np.max(np.abs(a[:,120:124]-ref[:,None]),axis=2)>12)>55)
  s,rgb,x=features(im,j);lab='empty' if s is None else classify(s.shape,s.tobytes());seen.append(lab)
  if lab in ('fish','bomb','bonus'):objects.append((x,j,lab))
 return keep,gates,objects,seen
spec={'native_fast':(4,0,'native',0,2000),'native_delayed':(12,10,'native',.10,2400),'dim_delayed':(12,12,'dim',.10,2000),'crt_distraction':(8,6,'crt_proxy',.07,2000),'gray_slow':(12,8,'gray',.10,2000)};cad,delay,tf,noise,n=spec[profile];rng=random.Random(82605+list(spec).index(profile));c=Core(str(so),str(rom),out,n if profile=='native_delayed' else 0);images=collections.deque(maxlen=delay+1);audit=collections.deque(maxlen=delay+1);counts=collections.Counter();conf=collections.Counter();records=[];maxlv=maxsc=0;prev=None;writer=None;raw=gzip.open(out/'states.bin.gz','wb');
for f in range(n):
 keys=set();obs=None
 # Decision uses only image history, clock, and fixed profile. No state passed to observe.
 if f==5:keys={2}
 elif f==8:keys={0}
 elif f>8 and f%cad==0 and images:
  obs=observe(transform(images[0],tf));keep,gs,objects,seen=obs
  if profile=='crt_distraction' and f%600>=450:pass
  elif rng.random()<noise:keys={rng.choice([0,4,5])}
  elif len(keep)!=1:keys={0}
  else:
   q=[(x,j) for x,j,lab in objects if (not gs[j])!=(lab in ('fish','bonus'))]
   if q:
    _,j=max(q);keys={0 if j==keep[0] else 4 if j<keep[0] else 5}
 # The external audit compares only AFTER the action has been chosen.
 if obs is not None and audit and audit[0][0]==1:
  s=audit[0];keep,gs,ob,seen=obs;counts['decisions_audited']+=1;counts['keeper_correct']+=int(keep==[s[3]])
  for j in range(s[2]):
   counts['gate_comparisons']+=1;counts['gate_correct']+=int((not gs[j])==bool(s[4]&(1<<j)))
   if s[11+j] in (0,1,2,7) and (s[11+j]==0 or 12<=s[15+j]<=108):conf[({0:'empty',1:'fish',2:'bomb',7:'bonus'}[s[11+j]],seen[j])]+=1
 c.run(keys,f);r=c.memory();raw.write(struct.pack('<H',sum(1<<j for j in keys))+r);counts['active']+=int(r[0]==1);maxlv=max(maxlv,r[5]);maxsc=max(maxsc,sum(((x>>4)*10+(x&15))*100**i for i,x in enumerate(r[8:11])))
 if prev:
  counts['losses']+=int(prev[0]==1 and r[1]<prev[1]);counts['starts']+=int(prev[0]!=1 and r[0]==1)
 prev=r;im=np.frombuffer(c.pixels,dtype=np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3][:,:,::-1].copy();images.append(im);audit.append(r)
 if profile=='native_delayed':
  if writer is None:writer=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','160x228','-r','60','-i','-','-an','-c:v','libx264','-threads','1','-preset','ultrafast','-crf','18','-pix_fmt','yuv420p',str(out/'silent.mp4')],stdin=subprocess.PIPE)
  writer.stdin.write(im.tobytes())
 if f%500==0:c.snapshot(f)
raw.close();c.close()
if writer:
 writer.stdin.close();assert writer.wait()==0;subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(out/'silent.mp4'),'-i',str(out/'tia_audio.wav'),'-c:v','copy','-c:a','aac',str(out/'gameplay.mp4')],check=True);(out/'silent.mp4').unlink()
res=dict(profile=profile,cadence=cad,visual_delay=delay,transform=tf,noise=noise,callbacks=n,counts=dict(counts),maxlevel=maxlv,maxscore=maxsc,confusion={f'{a}->{b}':v for (a,b),v in conf.items()},info=c.info);(out/'result.json').write_text(json.dumps(res,indent=2));print(json.dumps(res),flush=True)
