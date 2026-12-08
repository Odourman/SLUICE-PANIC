#!/usr/bin/env python3
"""Targeted same-controller replay/forced fixtures. Run from evidence work root."""
import ctypes as C, gzip, hashlib, json, os, sys, pathlib, collections, subprocess
import numpy as np
from PIL import Image
P=pathlib.Path.cwd();sys.path.insert(0,str(P/'research/evidence/e1e'))
from stella_libretro import Core,mapping_for
DT=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);
roms={'mint':P/'upstream/a/mint/E1E_VISUAL_I_MINT_NTSC.bin','lane':P/'candidate/a/I_MINT_LANE_NTSC.bin'}
ROM={'mint':'c41086b4911f3ab9ad26437a8c810b027dc723ef9a0ef221ce770740c8bdab7f','lane':'9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'}
CORES={'standard':'83feb84f804d854daffa5621e52ef5252214a3663bfc76af5214d2d8617e6dea','stella_closure':'33010108ad251e51ccea94089bfa5d94753acc6453f92db8b5e9c8126cf15fdd'}
def h(x):return hashlib.sha256(x).hexdigest()
def req(x,msg):
 if not x:raise RuntimeError(msg)
name,kind,core=sys.argv[1:4];rom=roms[name];req(h(rom.read_bytes())==ROM[name],'ROM pin');so=P/'core'/f'{core}.so';req(h(so.read_bytes())==CORES[core],'core pin')
out=P/'evidence/stella'/f'{name}_{kind}_{core}';out.mkdir(parents=True,exist_ok=False)
if kind in ('0','1'):
 s=np.frombuffer(gzip.decompress((P/'research/evidence/balance/checkpoint/agents'/f'E1E_{kind}_precision_23011/states.bin.gz').read_bytes()),np.uint8).reshape(-1,130)[:2400]; masks=[int(r[0])+256*int(r[1]) for r in s];keys=[{i for i in range(16) if x&(1<<i)} for x in masks];old=(P/'imint_dev/emulator/stella/replay'/f'I_MINT_{kind}'/'ram.bin').read_bytes();sel=set(range(12))|set(range(108,124))|set(range(480,496))|set(range(1428,1448))|set(range(2380,2400));
elif kind=='impact':
 keys=json.loads((P/'imint_dev/emulator/stella/impact/I_MINT/inputs.json').read_text());old=(P/'imint_dev/emulator/stella/impact/I_MINT/ram.bin').read_bytes();sel=set(range(12))|set(range(250,266))|set(range(418,434))|set(range(592,608))|set(range(1288,1308))|set(range(2288,2308))
elif kind=='forced':
 fixtures=json.loads((P/'imint_dev/emulator/stella/visual/I_MINT/states.json').read_text())['rows'];keys=[set()]*8;old=None;sel=set()
 # Extra explicit flash boundary combinations: same initialized RAM, all 3 transitions,
 # both variants and colors; diagnostic injected states, not natural reachability.
 orig=[x for x in fixtures if x['label'].startswith('L') and '_C' in x['label']]
 for lane in (1,2,3):
  for n in (0,1):
   for q in orig:
    x=json.loads(json.dumps(q));x['label']=f'flash{lane}_variant{n}_'+x['label'];x['input'].update({'31':lane,'32':8,'33':0x48,'86':n});fixtures.append(x)
else:raise RuntimeError(kind)
c=Core(str(so),str(rom),out,len(keys) if kind!='forced' else 0);m=mapping_for(c.desc);tmp=out/'trace.tmp';trace=None
if core=='stella_closure':trace=c.lib.retro_closure_trace;trace.argtypes=[C.c_char_p];trace.restype=C.c_int
ram=[];pix=[];samples=[];rows=[];vs=[];intervals=collections.Counter();vis=collections.Counter();maxpc={};free=[];spmin=255;busN=0;lastf=None;lastvs=None;vismax=0;rawcount=0
traceout=gzip.open(out/'tia.jsonl.gz','wt');timingout=gzip.open(out/'segments.jsonl.gz','wt');vid=None

def tick(keys,f,trace_this,label=None,video=False):
 global busN,spmin,lastf,lastvs,vismax,vid,rawcount
 if trace_this:req(trace(os.fsencode(tmp))==0,'trace open')
 c.run(keys,f);r=c.memory()[:91];ram.append(r);pix.append(h(c.pixels or b''));samples.append(c.counters['audio_samples']);
 if video and c.pixels:
  # actual core native pixel format (32-bit BGRX); video only, lossless hash remains raw
  im=Image.frombytes('RGB',(c.width,c.height),c.pixels,'raw','BGRX',c.pitch,1).resize((320,240),Image.Resampling.NEAREST)
  if vid is None:vid=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','320x240','-r','60','-i','-','-an','-c:v','libx264','-preset','ultrafast','-crf','18','-pix_fmt','yuv420p',str(out/'silent.mp4')],stdin=subprocess.PIPE)
  vid.stdin.write(im.tobytes())
 if not trace_this:return
 req(trace(None)==0,'trace close');z=np.fromfile(tmp,dtype=DT);req(len(z)>0,'nonempty trace');busN+=len(z);spmin=min(spmin,int(z['sp'].min()));a=z['addr']&0x1fff;w=z['w']==1;pc=z['pc'];bank=z['bank'];cy=z['cy'];tia=w&((a&0x1280)==0);reg=a&63
 fm=((a&0x1280)==0x80)&(w|((z['flags']==8)&~w))&((a&127)>=91)&((a&127)<=103)
 for t in z[fm]:free.append([f,int(t['bank']),int(t['pc']),int(t['addr']),int(t['w']),int(t['val'])])
 if lastf!=f-1:lastvs=None
 for vv in cy[tia&(reg==0)&((z['val']&2)!=0)]:
  vv=int(vv)
  if lastvs is not None:intervals[vv-lastvs]+=1
  lastvs=vv
 idx=np.flatnonzero(tia&(reg==2));i=idx[:-1];j=idx[1:];s=(bank[i]==1)&(bank[j]==1)&(((pc[i]>=0xf080)&(pc[i]<0xf44c))|((pc[i]>=0xf600)&(pc[i]<0xf900)))&(((pc[j]>=0xf080)&(pc[j]<0xf44c))|((pc[j]>=0xf600)&(pc[j]<0xf900)))&(j>i+1)
 cost=(cy[j[s]]-cy[i[s]+1]+1).astype(int);vis.update(cost.tolist());seg=[[int(x),int(y),int(k)] for x,y,k in zip(pc[i[s]],pc[j[s]],cost)];
 timingout.write(json.dumps([f,label,seg])+'\n')
 vals=[[int(t['cy']),int(t['line']),int(t['clock']),int(t['bank']),int(t['pc']),int(t['addr'])&63,int(t['val'])] for t in z[tia]];hot=[[int(t['cy']),int(t['addr'])&0x1fff,int(t['bank'])] for t in z[(a>=0x1ff6)&(a<=0x1ff9)]]
 traceout.write(json.dumps([f,label,vals,hot])+'\n')
 # retain actual raw bus on startup, one natural visible flash window and selected forced boundaries
 if f in (0,110,481,1430,2390) or (label and label.startswith(('flash1_variant0_L16_C0','flash2_variant0_L16_C0','flash3_variant0_L16_C0'))):
  (out/f'raw_{f:05d}.bus.gz').write_bytes(gzip.compress(tmp.read_bytes()));rawcount+=1
 lastf=f
if kind=='forced':
 for f in range(8):tick(set(),f,False)
 mem=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2));base=bytes(mem[:]);f=8
 for row in fixtures:
  for j in range(3):
   mem[:]=base
   for k,v in row['input'].items():
    k=int(k)
    if isinstance(v,list):mem[k:k+len(v)]=v
    else:mem[k]=v
   tick(set(),f,trace is not None and j==2,row['label']);f+=1
  p=c.snapshot(f);(out/p).rename(out/(row['label']+'.png'));rows.append({'label':row['label'],'frame':f-1,'input':row['input'],'RAM':ram[-1].hex(),'pixels':pix[-1]})
else:
 for f,k in enumerate(keys):
  buttons={m[x] for x in k} if kind=='impact' else k
  tick(buttons,f,trace is not None and f in sel,video=name=='lane' and kind=='impact' and core=='standard' and f<1200)
  if f in (10,24,112,160,480,800,1200,1430,2000,2399):c.snapshot(f)
c.close();traceout.close();timingout.close();tmp.unlink(missing_ok=True)
if vid:
 vid.stdin.close();req(vid.wait()==0,'ffmpeg');subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(out/'silent.mp4'),'-i',str(out/'tia_audio.wav'),'-t','20','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac',str(out/'gameplay.mp4')],check=True);(out/'silent.mp4').unlink()
(out/'ram.bin').write_bytes(b''.join(ram));(out/'pixelhash.json').write_text(json.dumps(pix));(out/'samples.json').write_text(json.dumps(samples));(out/'fixtures.json').write_text(json.dumps(rows,indent=2));res=dict(rom=name,kind=kind,info=c.info,callbacks=len(ram),prior_mint_RAM_exact=old==b''.join(ram) if old is not None else None,intervals=dict(intervals),visible_hist=dict(vis),visible_max=max(vis) if vis else None,over76=sum(n for x,n in vis.items() if x>76),bus_events=busN,minsp=spmin,free=free,raw_trace_count=rawcount,fixtures=len(rows),wav_sha256=h((out/'tia_audio.wav').read_bytes()) if (out/'tia_audio.wav').exists() else None);(out/'result.json').write_text(json.dumps(res,indent=2));print(json.dumps({k:v for k,v in res.items() if k not in ('free','visible_hist')}),flush=True)
