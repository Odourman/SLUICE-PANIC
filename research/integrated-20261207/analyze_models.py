#!/usr/bin/env python3
"""Research models: archived trace analysis, no Atari state edits. Python 3 + numpy + Pillow."""
from pathlib import Path
import numpy as np, json, gzip, hashlib, wave, collections, itertools, re
from PIL import Image, ImageDraw
P=Path(__file__).resolve().parent; D=P/'deliver';D.mkdir(exist_ok=True)
R={};V=P/'evidence/verification';B=P/'evidence/balance/checkpoint/agents'
# Actual palette diagnostic frame: 128 scanlines starting at y=15.
im=Image.open(P/'palette/all/frame_0000012.png').convert('RGB');rgb={i*2:im.getpixel((80,15+i)) for i in range(128)}
def lum(c):
 a=np.array(c)/255.;a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4);return float(a@[.2126,.7152,.0722])
def cr(a,b):
 x,y=sorted((lum(rgb[a]),lum(rgb[b])));return (y+.05)/(x+.05)
pal={};
for name,fish,water in [('baseline',[0x1e,0x3c,0xae,0xce,0x8e,0x6e],[0x84,0x86,0xa4,0xa6]),('visual',[0x1e,0x3e,0xae,0xce,0x9e,0xde],[0x86,0x88,0x94,0xa4])]:
 pal[name]={'fish':{f'{v:02X}':{f'{w:02X}':round(cr(v,w),3) for w in water} for v in fish},'other':{f'{v:02X}':{f'{w:02X}':round(cr(v,w),3) for w in water} for v in [0x00,0x08,0x6e,0x0e]},'water':{f'{w:02X}':rgb[w] for w in water},'min_fish':round(min(cr(v,w) for v in fish for w in water),3)}
 t=np.asarray(Image.open(P/f'palette/{name}/title.png').convert('RGB')); y,x=np.where(t[155:175].max(axis=2)>100);pal[name]['title_x_min_max']=[int(x.min()),int(x.max())];pal[name]['title_crop_lit_pixels_lost']={str(c):int(((x<c)|(x>=160-c)).sum()) for c in [0,4,8,12,16]}
R['palette']=pal
# actual side-by-side, not synthetic illustration
canvas=Image.new('RGB',(640,1040),'#111111');draw=ImageDraw.Draw(canvas)
for i,(l,c) in enumerate([(12,4),(8,5),(16,1),('title',None)]):
 for j,name in enumerate(['baseline','visual']):
  fn='title.png' if c is None else f'L{l}_C{c}.png';img=Image.open(P/'palette'/name/fn).convert('RGB').resize((320,228),Image.Resampling.NEAREST);y=i*260;canvas.paste(img,(j*320,y+24));draw.text((j*320+8,y+5),f'{name.upper()} | '+('Title' if c is None else f'Forced L{l} color {c}'),fill='white')
canvas.save(D/'visual_comparison.png')
# actual PCM, per-window energy and 100ms spectral summaries, no perceptual inference.
def readwav(p):
 with wave.open(str(p),'rb') as w: return w.getframerate(),w.getnchannels(),np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).astype(np.float64)
a,b=[V/'out'/f'audio_{n}'/'tia_audio.wav' for n in ('E1E','LATE_RAMP')];sr,ch,x=readwav(a);s2,c2,y=readwav(b);assert (sr,ch,x.shape)==(s2,c2,y.shape);z=y-x;rms=lambda a:float(np.sqrt(np.mean(a*a)));n=sr//10;N=len(x)//n;wx=x[:N*n].reshape(N,n,ch);wy=y[:N*n].reshape(N,n,ch);wz=wy-wx;werr=np.sqrt(np.mean(wz*wz,axis=(1,2)));order=np.argsort(werr);idx=int(order[-1]);win=np.hanning(n)[None,:,None];fft=lambda u:np.abs(np.fft.rfft(u*win,axis=1))**2;fx=fft(wx);fy=fft(wy);freq=np.fft.rfftfreq(n,1/sr);bands={}
for lo,hi in [(20,250),(250,1000),(1000,4000),(4000,10000),(10000,16000)]:
 mask=(freq>=lo)&(freq<hi);u=fx[:,mask].sum();v=fy[:,mask].sum();bands[f'{lo}-{hi}']=float(10*np.log10((v+1)/(u+1)))
R['audio']={'sample_rate':sr,'channels':ch,'frames':len(x),'duration_s':len(x)/sr,'different_values':int(np.count_nonzero(z)),'different_fraction':float(np.count_nonzero(z)/z.size),'baseline_rms':rms(x),'late_rms':rms(y),'difference_rms':rms(z),'peak_delta':int(np.max(np.abs(z))),'relative_difference_db':20*np.log10(rms(z)/rms(x)),'nonzero_100ms_windows':int(np.count_nonzero(werr)),'100ms_windows':N,'worst_window_start_s':idx/10,'worst_window_rms':float(werr[idx]),'band_energy_delta_db':bands}
# blind labels, original samples, no gain normalisation. Key deliberately separate.
start=max(0,min(int((idx/10-6)*sr),len(x)-12*sr));
for label,arr in [('X',y),('Y',x)]:
 with wave.open(str(D/f'listen_{label}.wav'),'wb') as w:w.setparams((ch,2,sr,0,'NONE','not compressed'));w.writeframes(arr[start:start+12*sr].astype('<i2').tobytes())
(D/'LISTEN_KEY_SEALED.txt').write_text(f'Open after listening: X=LATE_RAMP, Y=E1E. Source sample index {start}, length {12*sr}. No normalization.\n')
# RNG orbit, mapping frequencies (not conditional spawn distribution).
seen=[];v=1
while v not in seen:seen.append(v);v=(v>>1)^(0xb8 if v&1 else 0)
return_rng=v
fish=collections.Counter();
for v in seen:
 if v&1==0: k=(v>>1)&7;fish[k-6 if k>=6 else k]+=1
R['rng']={'period':len(seen),'returns_to':return_rng,'zero_fixed':True,'raw_nibble_zero_count':sum((v&15)==0 for v in seen),'color_counts_even_rng_only':dict(fish),'note':'Full LFSR orbit; actual conditional spawning/bonus/retire call pattern differs.'}
# Static phase equivalence, using bytes from actual assembled tables.
E=V/'native/E1E';T=P/'diagnostics/TABLE_EQUIV_PROBE'; sy=lambda d:{k:int(v,16) for k,v in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',(d/'NTSC_bank0.sym').read_text(),re.M)};es,ts=sy(E),sy(T);er=(E/'SLUICE_PANIC_NTSC.bin').read_bytes();tr=(T/'SLUICE_PANIC_NTSC.bin').read_bytes();tb=lambda r,s,k,n:r[s[k]-0xf000:s[k]-0xf000+n];boost=tb(er,es,'E1BBoost',16);gap=tb(er,es,'E1BGap',17);mid=tb(er,es,'E1MidGaps',4);late=tb(er,es,'E1LateGap',4);tab={k:tb(tr,ts,k,256) for k in ['FlowClassicBoost','FlowClassicGap','FlowExpertLevelMask','FlowPhaseFlags']};err=[]
for lv in range(256):
 for ph in range(256):
  ex=0 if lv<4 or 7<=lv<9 else ph&1 if lv<7 else int(ph&3==0) if lv<13 else int(ph%(2 if ph&32 else 4)==0)
  for mode,w,g in [(0,int((ph&7)<boost[min(lv,15)]),gap[min(lv,16)]),(1,ex,12 if lv<7 else (mid if lv<13 else late)[(ph>>5)&3])]:
   got=int((ph&7)<tab['FlowClassicBoost'][lv]) if not mode else int(bool(tab['FlowExpertLevelMask'][lv]&tab['FlowPhaseFlags'][ph]));gg=tab['FlowClassicGap'][lv] if not mode else 12 if lv<7 else tb(tr,ts,'E1MidGaps' if lv<13 else 'BalanceExpertMid' if lv<32 else 'BalanceExpertLate' if lv<96 else 'BalanceExpertFinal',4)[(ph>>5)&3]
   if (w,g)!=(got,gg):err.append((mode,lv,ph,w,g,got,gg))
R['table_equivalence']={'mode_level_phase_cases':131072,'errors':len(err),'first_errors':err[:5],'scope':'algebraic table values; not full CPU state equivalence'}
# Actual archive event extraction: first observed kind 1/2 at spawn, first pos>=112 or kind transition at verdict.
# Only continuous mode=1, no loss/restart transition; actual archived precision trace, not population data.
def read(p):return np.frombuffer(gzip.decompress(p.read_bytes()),np.uint8).reshape(-1,130)[:,2:93]
def events(s):
 pending={};out=[]
 for f in range(1,len(s)):
  a,b=s[f-1],s[f]
  if b[0]!=1 or a[0]!=1 or b[1]<a[1]:pending.clear();continue
  for l in range(4):
   k=int(b[11+l]);old=int(a[11+l]);p=int(b[15+l]);op=int(a[15+l]);
   if k in (1,2) and (old!=k or p<op):pending[l]=(f,k)
   if l in pending and old in (1,2) and (k in (3,4) and k!=old or p>=112 and op<112):
    start,kind=pending.pop(l);out.append((f,start,l,kind,int(b[5]),int(a[4])))
   elif k not in (1,2):pending.pop(l,None)
 return sorted(out)
A={};raw=[]
for v,m,seed in itertools.product(['E1E','LATE_RAMP'],[0,1],[17041,23011]):
 s=read(B/f'{v}_{m}_precision_{seed}'/'states.bin.gz');e=events(s);raw.extend((v,m,seed,*q) for q in e)
 for region,minlevel in [('all',0),('late',48 if m==0 else 32)]:
  t=[q for q in e if q[4]>=minlevel];d=[q[0]-q[1] for q in t];p=[(q[0]-u[0],abs(q[2]-u[2])) for u,q in zip(t,t[1:])];key=f'{v}/{m}/{region}';r=A.setdefault(key,{'duration':[],'pairs':[]});r['duration']+=d;r['pairs']+=p
for k,r in A.items():
 d=np.array(r.pop('duration'));p=np.array(r.pop('pairs'));r.update(n=len(d),lead_frames_q=[float(x) for x in np.quantile(d,[0,.1,.5,.9,1])] if len(d) else [],n_pairs=len(p),min_deadline_gap=int(p[:,0].min()) if len(p) else None,far_pairs_lt20=int(((p[:,0]<20)&(p[:,1]>=2)).sum()) if len(p) else 0,far_pairs_lt30=int(((p[:,0]<30)&(p[:,1]>=2)).sum()) if len(p) else 0)
R['trace_events']=A
(D/'trace_events.tsv').write_text('rom\tmode\tseed\tdeadline\tbirth\tlane\tkind\tlevel\tprevious_gates\n'+'\n'.join('\t'.join(map(str,q)) for q in raw)+'\n')
# Analytic response envelope, hypothesis not human sample. Three lane moves + toggle; combined pulse can save one action.
R['human_model']=[{'speed':v,'lead_ms':104/(50*v)*1000,'perception_ms':p*1000/60,'cadence_ms':c*1000/60,'distance':d,'sequential_slack_ms':104/(50*v)*1000-(p+(d+1)*c+1)*1000/60,'optimistic_combined_slack_ms':104/(50*v)*1000-(p+max(1,d)*c+1)*1000/60} for v,p,c,d in itertools.product([1,1.375,2,2.375,2.5,2.625],[12,18,24,30],[8,12,16,20],range(4))]
# Pairwise test design, generated cases are not executed. Deterministic greedy cover of all cross-dimension pairs.
factors={'mode':['Classic','Expert'],'object':['fish','bomb','octopus','none'],'flash':['none','error','bonus'],'transition':['normal','start','death','tier'],'input':['none','up','down','fire','fire+up','fire+down','opposed'],'lives':[1,3],'theme':[0,1,2,3]}; names=list(factors);candidates=list(itertools.product(*factors.values()));pairs=lambda r:{(i,r[i],j,r[j]) for i,j in itertools.combinations(range(len(r)),2)};cs=[pairs(r) for r in candidates];uncovered=set().union(*cs);total=len(uncovered);chosen=[]
while uncovered:
 idx=max(range(len(cs)),key=lambda i:len(cs[i]&uncovered));chosen.append(candidates[idx]);uncovered-=cs[idx]
(D/'pairwise_design.tsv').write_text('\t'.join(names)+'\n'+'\n'.join('\t'.join(map(str,r)) for r in chosen)+'\n');R['pairwise']={'cartesian_candidates':len(candidates),'cross_factor_pairs':total,'greedy_cases':len(chosen),'uncovered':len(uncovered),'status':'design only; prune invalid combinations and supplement reachability witnesses'}
(D/'model_results.json').write_text(json.dumps(R,indent=2));print(json.dumps({k:v for k,v in R.items() if k not in ('human_model','palette')},indent=2));print(json.dumps(R['palette'],indent=2))
