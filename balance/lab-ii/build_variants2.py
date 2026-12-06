"""Build small isolated source-table experiments on independently reproduced FLOW_OPT."""
import pathlib, subprocess, re, hashlib, json, shutil
P=pathlib.Path(__file__).resolve().parents[1]; base=P/'rebuild/FLOW_OPT'; kit=P/'tool/kit/bin/dasm'; out=P/'checkpoint/variants'; out.mkdir(exist_ok=True)
assert hashlib.sha256((base/'FLOW_OPT.bin').read_bytes()).hexdigest()=='bebf9f03ae23a8970ec30a2f6fd62d951059ff91c7bca8bba294bae5bd1c171f'
# Independent hypotheses: ease initial transition to 3/4 lanes; separate late Expert speed and density.
variants={'CLASSIC_ONRAMP':{'FlowClassicGap':{2:28,3:28,4:28,5:26,6:24,7:24,8:22,9:22}},'EXPERT_SPEED':{'FlowExpertLevelMask':{l:32 for l in range(80,256)}},'EXPERT_GAP':{'BalanceExpertLate':{0:9,1:12,3:14},'BalanceExpertFinal':{0:9,1:12,3:14}}, 'LATE_RAMP':{'FlowClassicGap':{l:12 for l in range(16,256)},'FlowClassicBoost':{l:([0,0,0,0,0,2,2,4,4,6,6,0,0,2,2,3][min(l,15)] if l<48 else 4) for l in range(256)},'FlowExpertLevelMask':{l:(0 if l<4 or 7<=l<9 else 4 if l<7 else 1 if l<13 else 8 if l<32 else 16 if l<96 else 32) for l in range(256)},'BalanceExpertMid':dict(enumerate([8,12,16,10])),'BalanceExpertLate':dict(enumerate([8,12,16,10])),'BalanceExpertFinal':dict(enumerate([8,12,16,10]))}}
ref=(base/'FLOW_OPT.bin').read_bytes();results={}
for name,edits in variants.items():
 d=out/name;d.mkdir(exist_ok=True);s=(base/'bank0.asm').read_text();expected={}
 for label,patch in edits.items():
  pattern=r'(^'+label+r':\s*)(\.byte [0-9,]+(?:\n    \.byte [0-9,]+)*)'
  m=re.search(pattern,s,re.M);assert m,label; vals=[int(x) for x in re.findall(r'\d+',m[2])];assert len(vals) in (4,256)
  for i,val in patch.items():
   if vals[i]!=val:expected[label,i]=(vals[i],val)
   vals[i]=val
  tab='\n    '.join('.byte '+','.join(map(str,vals[i:i+16])) for i in range(0,len(vals),16));s=s[:m.start(2)]+tab+s[m.end(2):]
 (d/'bank0.asm').write_text(s)
 for b in range(1,4):shutil.copy2(base/f'bank{b}.asm',d/f'bank{b}.asm')
 for b in range(4):
  with (d/f'bank{b}.log').open('w') as log:subprocess.run([str(kit),str(d/f'bank{b}.asm'),'-f3','-DTV=0',f'-o{d}/NTSC_bank{b}.bin',f'-l{d}/NTSC_bank{b}.lst',f'-s{d}/NTSC_bank{b}.sym'],stdout=log,stderr=subprocess.STDOUT,check=True)
 new=b''.join((d/f'NTSC_bank{b}.bin').read_bytes() for b in range(4));assert len(new)==16384 and new[4096:]==ref[4096:] and new[0xfc0:0x1000]==ref[0xfc0:0x1000]
 syms=lambda p:{k:int(v,16) for k,v in re.findall(r'^(\w+)\s+([0-9a-f]{4})\b',p.read_text(),re.M)}
 a=syms(base/'NTSC_bank0.sym');b=syms(d/'NTSC_bank0.sym');assert a==b
 changes={i:(x,y) for i,(x,y) in enumerate(zip(ref,new)) if x!=y};assert changes=={a[label]-0xf000+i:val for (label,i),val in expected.items()};assert all(a[x]%256==0 for x in ('FlowClassicGap','FlowClassicBoost','FlowExpertLevelMask','FlowPhaseFlags'))
 (d/(name+'.bin')).write_bytes(new);results[name]={'sha256':hashlib.sha256(new).hexdigest(),'size':len(new),'changed_bytes':len(changes),'changes':{hex(i):v for i,v in changes.items()},'symbol_maps_identical':True,'banks_1_3_and_f6_tail_identical':True}
 print(name,results[name]['sha256'],len(changes))
(out/'identities.json').write_text(json.dumps(results,indent=2))
