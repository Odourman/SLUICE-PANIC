#!/usr/bin/env python3
"""Read-only controller replays; trace sampled contiguous windows. No RAM writes."""
import sys,pathlib,ctypes as C,os,json,gzip,collections,numpy as np,hashlib
from PIL import Image
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P/'evidence/e1e'));from stella_libretro import Core
name,mode=sys.argv[1:3];m=int(mode);out=P/'replay'/f'{name}_{m}';out.mkdir(parents=True,exist_ok=True)
rom=P/'diagnostics'/name/'SLUICE_PANIC_NTSC.bin';s=np.frombuffer(gzip.decompress((P/'evidence/balance/checkpoint/agents'/f'E1E_{m}_precision_23011'/'states.bin.gz').read_bytes()),np.uint8).reshape(-1,130)
# L96 may not be reached in Classic before frame cap; trace real tier transitions only.
levels=[1,3,15,48,96] if not m else [7,13,32,96];windows=[]
for l in levels:
 x=np.where((s[:,2]==1)&(s[:,7]>=l))[0]
 if len(x):windows.append((int(x[0]),min(int(x[0])+80,len(s))))
# First 25 title frames plus windows; limit full replay to 23000 archived rows.
selected=set(range(25))|set(f for a,b in windows for f in range(a,b));limit=min(2400,len(s));s=s[:limit];selected={f for f in selected if f<limit and (f<25 or (f%4==0))};c=Core(str(P/'evidence/verification/out/stella_closure.so'),str(rom),out,min(limit,4000));T=c.lib.retro_closure_trace;T.argtypes=[C.c_char_p];T.restype=C.c_int;tmp=out/'trace.tmp'
dt=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);bad=[];hist=collections.Counter();vis=collections.Counter();pollmax={};last=None;lastf=None;bus=0;spmin=255;rows=[];events=[];free=0;pix=[];samples=[]
for f,r in enumerate(s):
 mask=int(r[0])+256*int(r[1]);sample=f in selected
 if sample:assert T(os.fsencode(tmp))==0
 c.run({i for i in range(16) if mask&(1<<i)},f);ram=c.memory()[:91]
 if ram!=r[2:93].tobytes():bad.append(f)
 rows.append(hashlib.sha256(ram).digest());pix.append(hashlib.sha256(c.pixels or b'').digest());samples.append(c.counters['audio_samples'])
 if not sample:continue
 assert T(None)==0;z=np.fromfile(tmp,dtype=dt);a=z['addr']&0x1fff;w=z['w']==1;pc=z['pc'];bank=z['bank'];cy=z['cy'];bus+=len(z);spmin=min(spmin,int(z['sp'].min()));free+=int((((a&0x1280)==0x80)&(w|((z['flags']==8)&~w))&((a&127)>=91)&((a&127)<=103)).sum())
 if lastf!=f-1:last=None
 for vv in cy[w&((a&0x1280)==0)&((a&63)==0)&((z['val']&2)!=0)]:
  vv=int(vv)
  if last is not None:hist[vv-last]+=1
  last=vv
 idx=np.flatnonzero(w&((a&0x1280)==0)&((a&63)==2));i=idx[:-1];j=idx[1:];sel=(bank[i]==1)&(bank[j]==1)&(((pc[i]>=0xf080)&(pc[i]<0xf44c))|((pc[i]>=0xf600)&(pc[i]<0xf900)))&(((pc[j]>=0xf080)&(pc[j]<0xf44c))|((pc[j]>=0xf600)&(pc[j]<0xf900)))&(j>i+1)
 ns=(cy[j[sel]]-cy[i[sel]+1]+1).astype(int);vis.update(ns.tolist());
 for t in z[w&(a==0x296)]:
  polls=cy[(~w)&(a==0x284)&(cy>t['cy'])]
  if len(polls):
   n=int(polls[0]-t['cy']);key=str(int(t['val']));pollmax[key]=max(n,pollmax.get(key,0))
 if f<4000:
  aud=z[w&((a&0x1280)==0)&((a&63)>=0x15)&((a&63)<=0x1a)]
  events.extend([f,int(t['cy']),int(t['addr'])&63,int(t['val'])] for t in aud)
 if f in (10,24) or any(f==x+40 for x,y in windows):c.snapshot(f)
 lastf=f
c.close();tmp.unlink(missing_ok=True);(out/'ramhash.bin').write_bytes(b''.join(rows));(out/'pixelhash.bin').write_bytes(b''.join(pix));(out/'samples.json').write_text(json.dumps(samples));(out/'audio_events.json').write_text(json.dumps(events));res={'name':name,'mode':m,'callbacks':limit,'archived_RAM_mismatch':len(bad),'first_bad':bad[:20],'trace_windows':windows,'trace_frames':len(selected),'bus_events':bus,'intervals':dict(hist),'visible_segments':sum(vis.values()),'visible_max':max(vis) if vis else None,'exact76':vis[76],'over76':sum(n for v,n in vis.items() if v>76),'max_first_poll':pollmax,'stack_min':spmin,'free_semantic_access':free,'wav_sha256':hashlib.sha256((out/'tia_audio.wav').read_bytes()).hexdigest()};(out/'result.json').write_text(json.dumps(res,indent=2));print(json.dumps(res),flush=True)
