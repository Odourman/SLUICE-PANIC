"""One continuous new controller-only demo, raw emulator PCM and native pixels."""
import sys,pathlib,subprocess,hashlib,json,struct,wave,collections,random,gzip,numpy as np
from stella_libretro import Core,mapping_for
root=pathlib.Path(__file__).resolve().parent.parent;out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True);rom=root/'SLUICE_PANIC_RC5_E1_NTSC.bin';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='698711fbbb8f2a0c71fe86464890d3be35cba312e1df4cdff7653a6adb71bec4';c=Core(sys.argv[1],str(rom),out,18000);assert c.pixfmt==1;m=mapping_for(c.desc);stages=['title','classic','classic_loss','classic_hold','switch','expert','expert_loss','expert_idle','restart','end'];stage=0;entered=0;log=[];p=None;inputs=bytearray();n=0;fps=c.info['fps'];vid=None;colors=set();bonus=0;lost=0;maxlv=[0,0];deathframes=[];starts=0; raw=gzip.open(out/'states.bin.gz','wb',compresslevel=1);phase_frames=collections.Counter();score=lambda r,o:sum(((x>>4)*10+(x&15))*100**j for j,x in enumerate(r[o:o+3])); events=[]
def advance(f):
 global stage,entered
 stage+=1;entered=f;log.append([f,stages[stage]]);print(f,stages[stage],flush=True);c.snapshot(f)
for f in range(18000):
 keys=set()
 if stage==0 and f==60:keys={0};advance(f)
 elif stage in (1,5):
  if f-entered>=2400:advance(f)
  elif p and p[0]==1 and f%4==0:
   q=[(p[15+j],j) for j in range(p[2]) if p[11+j] in (1,2) and bool(p[4]&(1<<j))!=(p[11+j]==1)]
   if not q:q=[(p[15+j],j) for j in range(p[2]) if p[11+j]==7 and not p[4]&(1<<j)]
   if q:
    _,j=max(q);keys={0 if j==p[3] else 4 if j<p[3] else 5}
  elif p and p[0]==2 and not p[32] and not p[25]:keys={0}
 elif stage==2 and p and p[0]==2:advance(f);keys={0,2} if False else {0}
 elif stage==3:
  if f-entered<125:keys={0}
  elif f-entered==130:advance(f)
 elif stage==4:
  if f-entered==1:keys={2}
  elif f-entered==75:keys={0};advance(f)
 elif stage==6 and p and p[0]==2:advance(f)
 elif stage==7 and f-entered==300:advance(f);keys={0}
 elif stage==8 and f-entered==150:advance(f)
 elif stage==9:break
 c.run(keys,f);r=c.memory();mask=sum(1<<k for k in keys);inputs.extend(struct.pack('<H',mask));raw.write(struct.pack('<H',mask)+r);phase_frames[stages[stage]]+=1
 if r[0]==1:maxlv[r[86]]=max(maxlv[r[86]],r[5]);colors.update(r[19+j] for j in range(4) if r[11+j]==1)
 if p:
  for j in range(4):
   if p[11+j]==0 and r[11+j]==7:bonus+=1;events.append([f,'bonus_spawn',j]);c.snapshot(f)
  if p[0]==1 and r[1]<p[1]:lost+=1;events.append([f,'loss',r[1],r[32]]);c.snapshot(f)
  if p[0]==1 and r[0]==2:deathframes.append(f);events.append([f,'collapse_start',r[32],score(r,8),score(r,88)]);c.snapshot(f)
  if p[0]==2 and p[32] and r[0]==2 and r[32]==0:events.append([f,'collapse_end',score(r,8),score(r,88)]);c.snapshot(f)
  if p[0]!=1 and r[0]==1:starts+=1;events.append([f,'start',r[86],score(r,88)]);c.snapshot(f)
 if f%600==0:c.snapshot(f)
 if c.pixels:
  if vid is None:vid=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-threads','1','-f','rawvideo','-pix_fmt','bgr0','-s',f'{c.width}x{c.height}','-r','60','-i','-','-an','-c:v','libx264','-threads','1','-preset','ultrafast','-crf','18','-pix_fmt','yuv420p',str(out/'silent.mp4')],stdin=subprocess.PIPE)
  vid.stdin.write(c.pixels if c.pitch==c.width*4 else b''.join(c.pixels[y*c.pitch:y*c.pitch+c.width*4] for y in range(c.height)))
 p=r;n+=1
c.close();raw.close();vid.stdin.close();assert vid.wait()==0;subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(out/'silent.mp4'),'-i',str(out/'tia_audio.wav'),'-c:v','copy','-c:a','aac','-shortest',str(out/'gameplay.mp4')],check=True);(out/'silent.mp4').unlink();(out/'inputs.u16le').write_bytes(inputs)
with wave.open(str(out/'tia_audio.wav'),'rb') as w:pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2');audio=dict(rate=w.getframerate(),channels=w.getnchannels(),samples=int(len(pcm)),peak=int(np.abs(pcm.astype(np.int32)).max()),clipped=int((np.abs(pcm.astype(np.int32))>=32767).sum()),nonzero=int(np.count_nonzero(pcm)),dual_mono=bool(np.array_equal(pcm[::2],pcm[1::2])))
result=dict(info=c.info,callbacks=n,counts=c.counters,stage=stages[stage],stage_log=log,phase_frames=dict(phase_frames),max_level=maxlv,colors=sorted(colors),bonuses=bonus,losses=lost,deathframes=deathframes,starts=starts,events=events,audio=audio);(out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
