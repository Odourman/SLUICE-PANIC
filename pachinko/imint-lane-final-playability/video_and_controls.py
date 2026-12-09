"""Representative exact-ROM natural controller-only video, RAM-informed operator (not visual proxy)."""
from playability import P,ROM,SO,Core,rgb,state_score
import pathlib,subprocess,hashlib,collections,json,gzip,struct,wave
import numpy as np
from PIL import Image
out=P/'gameplay';out.mkdir(exist_ok=True);c=Core(str(SO),str(ROM),out,20000);raw=gzip.open(out/'states.bin.gz','wb');inputs=[];events=[];checks=[];seen=set();prev=None;f=0;stage='title';counts=collections.Counter();maxlevels=[0,0];first={} ;pix=hashlib.sha256()
vid=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','160x228','-r','60','-i','-','-an','-c:v','libx264','-threads','2','-preset','ultrafast','-crf','17','-pix_fmt','yuv420p',str(out/'silent.mp4')],stdin=subprocess.PIPE)
def note(label,r):
 events.append(dict(frame=f-1,stage=stage,event=label,mode=r[0],variant=r[86],level=r[5],lives=r[1],score=state_score(r),best=state_score(r,88)))
 if label not in first:first[label]=f-1;Image.fromarray(rgb(c)).save(out/(label.replace(' ','_')+'.png'))
def step(keys=()):
 global f,prev
 c.run(keys,f);r=c.memory();a=rgb(c);vid.stdin.write(a.tobytes());pix.update(a.tobytes());m=sum(1<<j for j in keys);inputs.append(m);raw.write(struct.pack('<H',m)+r);f+=1;counts['callbacks']+=1;counts['mode'+str(r[0])]+=1
 if r[0]==1:
  maxlevels[r[86]]=max(maxlevels[r[86]],r[5]);counts['active_'+str(r[86])]+=1
  for j in range(r[2]):
   if r[11+j]==1:seen.add(r[19+j])
   if r[11+j]==7 and (not prev or prev[11+j]!=7):counts['bonus_spawn']+=1;note('bonus',r)
 if prev:
  if prev[0]!=1 and r[0]==1:counts['starts']+=1;note('start_'+str(r[86]),r)
  if prev[0]==1 and r[1]<prev[1]:counts['losses']+=1;note('life_loss',r)
  if prev[0]==1 and r[0]==2:counts['gameover']+=1;note('collapse',r)
  if prev[0]==2 and prev[32] and r[0]==2 and not r[32]:note('game_over',r);counts['complete_collapse']+=1
  for j in range(r[2]):
   if prev[11+j]==1 and r[11+j]==3:counts['fish_success']+=1
   if prev[11+j]==2 and r[11+j]==4:counts['bomb_closed']+=1;note('bomb_closed',r)
   if prev[11+j]==1 and r[11+j]==5 and r[0]==1:counts['fish_closed']+=1;note('fish_closed',r)
   if prev[11+j]==2 and r[11+j]==6:counts['bomb_open']+=1;note('bomb_open',r)
   if prev[11+j]==7 and r[11+j]==8:counts['bonus_success']+=1;note('bonus_success',r)
 prev=r;return r

def chk(label,ok):checks.append([label,bool(ok)])
def good(r):
 if r[0]!=1 or f%4:return set()
 q=[(r[15+j],j) for j in range(r[2]) if r[11+j] in (1,2) and bool(r[4]&(1<<j))!=(r[11+j]==1)]
 if not q:q=[(r[15+j],j) for j in range(r[2]) if r[11+j]==7 and not r[4]&(1<<j)]
 if q:
  _,j=max(q);return {0 if j==r[3] else 4 if j<r[3] else 5}
 return set()
for i in range(90):r=step()
note('title',r);stage='classic controls';r=step([0]);chk('Classic starts 3 lives, level1',r[0]==1 and r[86]==0 and r[1]==3 and r[5]==1);r=step();k=r[3];g=r[4];held=[step([0])[4] for _ in range(20)];chk('held FIRE toggles once',all(x==g^(1<<k) for x in held));r=step();g=r[4];k=r[3];r=step([0,5]);chk('FIRE uses old lane before DOWN',r[4]==g^(1<<k) and r[3]==min(r[2]-1,k+1));r=step();r=step([4]);chk('UP moves keeper',r[3]==k);r=step()
stage='classic play';note('classic_segment',r)
for i in range(2050):r=step(good(r))
stage='classic natural fail';note('classic_fail_segment',r)
for i in range(2500):
 r=step()
 if r[0]==2:break
chk('Classic natural game over',r[0]==2);sc=r[8:11];best=r[88:91];t=r[32]
for i in range(150):r=step([0])
chk('FIRE held across collapse does not restart',r[0]==2 and r[32]==0 and r[8:11]==sc and r[88:91]==best);chk('terminal timer begins at 96',t==96)
r=step();stage='switch to Expert';r=step([2]);chk('SELECT after Game Over switches mode',r[0]==0 and r[86]==1);r=step()
for i in range(58):r=step()
note('expert_title',r);r=step([0]);chk('Expert starts 3 lives level7 four lanes',r[0]==1 and r[86]==1 and r[2]==4 and r[5]==7 and r[1]==3 and r[88:91]==best);r=step();stage='expert play';note('expert_segment',r)
for i in range(2400):r=step(good(r))
stage='expert wrong bomb';note('expert_fail_segment',r)
# Intentionally choose one approaching bomb and open its lane; ordinary controller, no forced RAM.
chosen=None
for i in range(1200):
 if r[0]!=1:break
 if chosen is None:
  q=[(r[15+j],j) for j in range(r[2]) if r[11+j]==2 and r[15+j]<80]
  if q:_,chosen=max(q)
 keys=set()
 if chosen is not None and r[11+chosen]==2:
  if f%2==0:
   if r[3]!=chosen:keys={4 if chosen<r[3] else 5}
   elif not r[4]&(1<<chosen):keys={0}
 else:keys=good(r) if chosen is None else set()
 r=step(keys)
 if chosen is not None and r[11+chosen]==6:break
for i in range(2500):
 r=step()
 if r[0]==2 and r[32]==0:break
chk('Expert Game Over',r[0]==2 and r[32]==0);sc=r[8:11];best=r[88:91]
for i in range(90):r=step()
stage='restart';r=step([0]);chk('fresh FIRE restarts, retained BEST',r[0]==1 and r[1]==3 and r[8:11]==bytes(3) and r[88:91]==best);r=step()
for i in range(100):r=step(good(r))
stage='reset';r=step([0,2,3]);chk('RESET priority over SELECT/FIRE, BEST retained',r[0]==1 and r[86]==1 and r[1]==3 and r[8:11]==bytes(3) and r[88:91]==best)
for i in range(90):r=step()
raw.close();c.close();vid.stdin.close();assert vid.wait()==0; (out/'inputs.u16le').write_bytes(np.array(inputs,dtype='<u2').tobytes());mp=out/'FISH_SLUICE_I_MINT_LANE_GAMEPLAY.mp4';subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(out/'silent.mp4'),'-i',str(out/'tia_audio.wav'),'-c:v','copy','-c:a','aac','-ar','32000',str(mp)],check=True);(out/'silent.mp4').unlink();subprocess.run(['ffmpeg','-v','error','-i',str(mp),'-f','null','-'],check=True);probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(mp)]));(out/'ffprobe.json').write_text(json.dumps(probe,indent=2));
with wave.open(str(out/'tia_audio.wav'),'rb') as w:pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('int32');audio=dict(rate=w.getframerate(),channels=w.getnchannels(),values=len(pcm),peak=int(abs(pcm).max()),clipping=int((abs(pcm)>=32767).sum()),nonzero=int(np.count_nonzero(pcm)))
res=dict(info=c.info,checks=checks,counts=dict(counts),colors=sorted(seen),maxlevels=maxlevels,events=events,first=first,pcm=audio,video_sha256=hashlib.sha256(mp.read_bytes()).hexdigest(),native_rgb_sha256=pix.hexdigest(),scope='Actual ROM/controller-only, RAM-informed operator, deliberate wrong-bomb/death sequence. Original TIA PCM; MP4 AAC resampled 32kHz. No forced RAM in video.');(out/'result.json').write_text(json.dumps(res,indent=2));print({k:v for k,v in res.items() if k not in ('events','info')},flush=True)
