"""Record actual controller replay excerpts with original audio. Check full allocated RAM replay."""
import sys, pathlib, hashlib, json, gzip, subprocess, wave, numpy as np
from agents import ROOT,LAB,OUT,ROM,SO
sys.path.insert(0,str(LAB/'pach/tools'));from stella_libretro import Core
v=sys.argv[1];m=int(sys.argv[2]);seed=int(sys.argv[3]);out=OUT/'video'/f'{v}_{m}';out.mkdir(parents=True,exist_ok=True)
if seed==9929:
 source=LAB/'runs'/f'{"FLOW" if v=="FLOW_OPT" else v}_{m}_precision_9929'/'states.bin.gz'
else:source=OUT/'agents'/f'{v}_{m}_precision_{seed}'/'states.bin.gz'
data=np.frombuffer(gzip.decompress(source.read_bytes()),np.uint8).reshape(-1,130);s=data[:,2:];begin=int(np.where(s[:,0]==1)[0][0]); thresholds=[7 if m else 1,45 if m else 35,100 if m else 96];wins=[]
for i,t in enumerate(thresholds):
 st=begin if i==0 else int(np.where((s[:,0]==1)&(s[:,5]>=t))[0][0]);en=min(len(data),st+480);assert en-st==480;wins.append((st,en,('early','mid','late')[i]))
c=Core(str(SO),str(ROM[v]),out,len(data));matches=0;bad=[];clips=[];vid=None
for f,row in enumerate(data[:wins[-1][1]]):
 mask=int(row[0])+256*int(row[1]);before=c.counters['audio_samples'];c.run({i for i in range(16) if mask&(1<<i)},f);r=c.memory();matches+=r[:91]==row[2:93].tobytes()
 if r[:91]!=row[2:93].tobytes() and len(bad)<20:bad.append(f)
 for st,en,tag in wins:
  if st<=f<en:
   if f==st:
    clips.append(dict(tag=tag,start_frame=st,end_frame=en,source_level=int(r[5]),start_sample=before))
    label=f'{v} {"Expert" if m else "Classic"} - {tag} - level {r[5]}'
    # Titles are editorial labels; actual game pixels are nearest-neighbor scaled only.
    vf=f"scale=640:480:flags=neighbor,pad=640:520:0:40:black,drawtext=text='{label}':x=10:y=10:fontsize=20:fontcolor=white"
    vid=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr0','-s',f'{c.width}x{c.height}','-r','60','-i','-','-vf',vf,'-an','-c:v','libx264','-threads','1','-preset','ultrafast','-crf','18','-pix_fmt','yuv420p',str(out/f'{tag}_silent.mp4')],stdin=subprocess.PIPE)
   vid.stdin.write(b''.join(c.pixels[y*c.pitch:y*c.pitch+c.width*4] for y in range(c.height)))
   if f==en-1:
    clips[-1].update(end_sample=c.counters['audio_samples'],end_level=int(r[5]));vid.stdin.close();assert vid.wait()==0;vid=None
c.close();assert not bad and matches==wins[-1][1],(matches,bad)
for clip in clips:
 tag=clip['tag'];wav=out/f'{tag}_pcm.wav'
 with wave.open(str(out/'tia_audio.wav'),'rb') as src:
  src.setpos(clip['start_sample']);raw=src.readframes(clip['end_sample']-clip['start_sample']);params=src.getparams()
 with wave.open(str(wav),'wb') as dst:dst.setparams(params);dst.writeframes(raw)
 subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(out/f'{tag}_silent.mp4'),'-i',str(wav),'-c:v','copy','-c:a','aac','-ar','32000',str(out/f'{tag}.mp4')],check=True)
 (out/f'{tag}_silent.mp4').unlink()
 (out/f'{tag}_pcm.wav').unlink()
(out/'tia_audio.wav').unlink();res=dict(variant=v,mode=m,source_trace=str(source.relative_to(ROOT)),source_trace_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),rom_sha=c.info['rom_sha256'],frames=matches,allocated_ram_match=matches,bad=bad,clips=clips,method='actual replay from title, no state writes; original TIA PCM encoded AAC, editorial header, cuts between excerpts');(out/'result.json').write_text(json.dumps(res,indent=2));print('DONE',res,flush=True)
