"""Selected old controller logs re-executed with new continuous trace. No RAM writes."""
import pathlib,sys,hashlib,ctypes as C,gzip,struct,json,collections,os,wave
import numpy as np
from PIL import Image
from stella_libretro import Core,VIDEO,AUDIO,BATCH
root=pathlib.Path(__file__).resolve().parent;prior=root.parent/'prior';name,variant=sys.argv[1:3];out=root/'windows'/name/variant;out.mkdir(parents=True,exist_ok=True)
win=json.loads((root/'selected_windows.json').read_text())[name];start,end=win['start'],win['end'];rom=prior/(variant+'.bin');sha=hashlib.sha256(rom.read_bytes()).hexdigest();assert sha=={'E1E':'8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b','E1D':'37254135026e805cc74bf8e66bfb513312f929e23054eb8e00e55a7ba62c4a28'}[variant]
so=prior/'reference/health/cores/stella_closure.so';assert hashlib.sha256(so.read_bytes()).hexdigest()=='33010108ad251e51ccea94089bfa5d94753acc6453f92db8b5e9c8126cf15fdd'
window_only='--window-only-audio' in sys.argv; c=Core(str(so),str(rom),out,0 if window_only else end+1);c.audio_frames=end+1;data=np.frombuffer(gzip.decompress((prior/'raw'/name/'states.bin.gz').read_bytes()),dtype=np.uint8).reshape(-1,130);raw=(prior/'raw'/name/'inputs.u16le').read_bytes();assert len(raw)==2*len(data);trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int;tmp=out/'bus.tmp';dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);rows=[];last=None;hist=collections.Counter();removed=reserved=0;minsp=255;events=0;mismatch=[];pix=[];state=[];bankhist=collections.Counter();pollmax=[0,0];rgb=[];focus=win['focus']
fast='--fast-prefix' in sys.argv
if fast:
 @VIDEO
 def skip_video(ptr,w,h,pitch):pass
 @AUDIO
 def skip_audio(l,r):pass
 @BATCH
 def skip_batch(ptr,n):return n
 c.lib.retro_set_video_refresh(skip_video);c.lib.retro_set_audio_sample(skip_audio);c.lib.retro_set_audio_sample_batch(skip_batch)
for f in range(end+1):
 mask=int.from_bytes(raw[2*f:2*f+2],'little');keys={j for j in range(16) if mask&(1<<j)};tr=f>=start
 if f==start-1 and fast:
  c.lib.retro_set_video_refresh(c.refs[1]);c.lib.retro_set_audio_sample(c.refs[2]);c.lib.retro_set_audio_sample_batch(c.refs[3])
 if f==start and window_only:
  c.wav=wave.open(str(out/'tia_audio.wav'),'wb');c.wav.setparams((2,2,31440,0,'NONE','not compressed'))
 if tr:assert trace(os.fsencode(tmp))==0
 c.run(keys,f);r=c.memory();
 if r[:91]!=data[f,2:93].tobytes():mismatch.append(f)
 if tr:
  assert trace(None)==0;z=np.fromfile(tmp,dtype=dt);a=z['addr']&0x1fff;w=z['w']==1;iv=[]
  for v in z[w&((a&0x1280)==0)&((a&63)==0)&((z['val']&2)!=0)]['cy']:
   v=int(v)
   if last is not None and v>last:iv.append(v-last);hist[v-last]+=1
   last=v
  n=0
  for bank,rs in {1:[(0x152a,0x1545),(0x155e,0x1565),(0x1950,0x1982)],2:[(0x12bf,0x12e7)],3:[(0x1000,0x1185)]}.items():
   for lo,hi in rs:n+=int(((z['bank']==bank)&(a>=lo)&(a<hi)).sum())
  removed+=n;free=int((w&((a&0x1280)==0x80)&((a&127)>=91)&((a&127)<=103)).sum());reserved+=free;minsp=min(minsp,int(z['sp'].min()));events+=len(z);hs=z[(a>=0x1ff6)&(a<=0x1ff9)];banks=[int(x&3) for x in hs['addr']-0x1ff6];bankhist[','.join(map(str,banks))]+=1
  aw=[[int(q['cy']-z['cy'][0]),int(q['addr']&63),int(q['val'])] for q in z[w&((a&0x1280)==0)&((a&63)>=0x15)&((a&63)<=0x1a)]]
  for t in z[w&(a==0x296)]:
   q=z[(~w)&(a==0x284)&(z['cy']>t['cy'])];idx=0 if t['val']==35 else 1
   if len(q):pollmax[idx]=max(pollmax[idx],int(q[0]['cy']-t['cy']))
  image=np.frombuffer(c.pixels,dtype=np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3][:,:,::-1].copy();rgb.append(image);state.append(list(r[:91]));rows.append(dict(frame=f,input=mask,ram=r[:91].hex(),pixel=hashlib.sha256(c.pixels).hexdigest(),raster=iv,bank_sequence=banks,audio=aw,removed=n,free=free,sp=int(z['sp'].min()),bus_events=len(z),bus_hash=hashlib.sha256(z.tobytes()).hexdigest()))
  if f in (start,focus,end): (out/f'bus_{f}.gz').write_bytes(gzip.compress(tmp.read_bytes()));c.snapshot(f)
c.close();tmp.unlink(missing_ok=True);np.savez_compressed(out/'pixels_states.npz',rgb=np.stack(rgb),ram=np.array(state,dtype=np.uint8));(out/'rows.json.gz').write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode()));
# Preserve audio only for the traced window; retain actual preceding prefix hashes via RAM match. Audio samples per callback nominal 524, exact full WAV retained as temporary only.
with wave.open(str(out/'tia_audio.wav'),'rb') as w: pcm=w.readframes(w.getnframes());rate=w.getframerate();nch=w.getnchannels()
# PCM alignment only for full replay: compare full-stream digest and raw frame count, retain excerpt marked approximate offset.
fullhash=hashlib.sha256(pcm).hexdigest();total=len(pcm)//(2*nch);offset=0 if window_only else round(start*rate/c.info['fps']);length=round(len(rows)*rate/c.info['fps']);part=pcm[offset*2*nch:(offset+length)*2*nch];(out/'tia_audio.wav').unlink()
with wave.open(str(out/'window_audio.wav'),'wb') as w:w.setparams((nch,2,rate,0,'NONE','not compressed'));w.writeframes(part)
res=dict(profile=name,rom=sha,info=c.info,prefix_callbacks=end+1,matched_prior_91=end+1-len(mismatch),mismatch=mismatch[:20],window=[start,end],traced=len(rows),raster=dict(hist),removed=removed,free=reserved,min_sp=minsp,bus_events=events,bank_sequences=dict(bankhist),pollmax=pollmax,pcm_scope="window" if window_only else "prefix+window",full_pcm_sha256=fullhash,full_pcm_samples=total,excerpt_offset=offset,excerpt_samples=len(part)//(2*nch));(out/'result.json').write_text(json.dumps(res,indent=2));print(json.dumps(res),flush=True)
