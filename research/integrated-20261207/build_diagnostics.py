#!/usr/bin/env python3
"""RESEARCH ONLY: native source builds; never product candidates. Run after approved SMOKE_PASS."""
from pathlib import Path
import hashlib, re, json, subprocess, difflib
P=Path(__file__).resolve().parent;assert 'SMOKE_PASS' in (P/'smoke.log').read_text();E=P/'evidence/verification/native/E1E';L=P/'evidence/verification/native/LATE_RAMP';kit=P/'kit/kit/bin/dasm';out=P/'diagnostics';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p).hexdigest()
assert sha((E/'SLUICE_PANIC_NTSC.bin').read_bytes())=='8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b'
assert sha((L/'SLUICE_PANIC_NTSC.bin').read_bytes())=='933620520161c4d59b1ca014bd17be5b4463c095d1181bcb04dfd35c3c5ff94a'
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def bits(a,b,c):return [(a>>i)&1 for i in range(4,8)]+[(b>>i)&1 for i in range(7,-1,-1)]+[(c>>i)&1 for i in range(8)]
def pack(x):return [sum(x[i]<<(i+4) for i in range(4)),sum(x[i+4]<<(7-i) for i in range(8)),sum(x[i+12]<<i for i in range(8))]
def text(s):
 tab=[list(map(int,re.search(r'^DTxt%d: .byte (.*)$'%j,s,re.M)[1].split(','))) for j in range(6)]
 for r in range(35,40):
  old=bits(*[t[r] for t in tab[:3]])+bits(*[t[r] for t in tab[3:]]);new=[0]*40
  for a,b in zip([0,4,8,12,20,24,28,32,36],[2,6,10,14,19,23,27,31,35]):new[b:b+3]=old[a:a+3]
  for j,v in enumerate(pack(new[:20])+pack(new[20:])):tab[j][r]=v
 for j in range(6):s=re.sub(r'^DTxt%d: .byte .*?$'%j,'DTxt%d: .byte '%j+','.join(map(str,tab[j])),s,flags=re.M)
 return s
def palette(s,b):
 if b==1:return once(s,'FishColors: .byte $1E,$3C,$AE,$CE,$8E,$6E,$1E,$3C','FishColors: .byte $1E,$3E,$AE,$CE,$9E,$DE,$1E,$3E')
 if b==2:return once(s,'WaterThemes: .byte $84,$86,$A4,$A6','WaterThemes: .byte $86,$88,$94,$A4')
 return s
def lane(s):
 s=once(s,'LaneStart:\n    ldx lane\n    lda #$21','LaneStart:\n    ldx lane\nLaneStartReady:\n    lda #$21')
 return once(s,'    inc lane\n    lda lane\n    cmp #4\n    beq Footer\n    jmp LaneStart','    inc lane\n    ldx lane\n    cpx #4\n    beq Footer\n    jmp LaneStartReady')
def tables(s):
 for label,fun in [('FlowClassicBoost',lambda l:3 if l>=48 else None),('FlowExpertLevelMask',lambda l:8 if l>=32 else None)]:
  pat=r'(^'+label+r':\s*)(\.byte [0-9,]+(?:\n    \.byte [0-9,]+)*)';m=re.search(pat,s,re.M);assert m;v=list(map(int,re.findall(r'\d+',m[2])));assert len(v)==256;v=[fun(i) if fun(i) is not None else x for i,x in enumerate(v)];s=s[:m.start(2)]+'\n    '.join('.byte '+','.join(map(str,v[i:i+16])) for i in range(0,256,16))+s[m.end(2):]
 return s
variants={'BASE_REBUILD':E,'VISUAL_PROBE':E,'LANE_PROBE':E,'TABLE_EQUIV_PROBE':L,'LANE_TABLE_PROBE':L};records={}
for name,base in variants.items():
 d=out/name;d.mkdir(exist_ok=True);reference=(base/'SLUICE_PANIC_NTSC.bin').read_bytes();diff=[]
 for b in range(4):
  old=(base/f'bank{b}.asm').read_text();s=old
  if name=='VISUAL_PROBE':s=palette(s,b);s=text(s) if b==1 else s
  if name in ('LANE_PROBE','LANE_TABLE_PROBE') and b==1:s=lane(s)
  if name in ('TABLE_EQUIV_PROBE','LANE_TABLE_PROBE') and b==0:s=tables(s)
  diff.extend(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile=f'bank{b}.asm',tofile=f'bank{b}.asm'))
  (d/f'bank{b}.asm').write_text(s)
  with (d/f'bank{b}.log').open('w') as log:subprocess.run([str(kit),str(d/f'bank{b}.asm'),'-f3','-DTV=0',f'-o{d}/NTSC_bank{b}.bin',f'-l{d}/NTSC_bank{b}.lst',f'-s{d}/NTSC_bank{b}.sym'],stdout=log,stderr=subprocess.STDOUT,check=True)
  subprocess.run([str(kit),str(d/f'bank{b}.asm'),'-f3','-DTV=0',f'-o{d}/repeat_bank{b}.bin'],stdout=subprocess.DEVNULL,check=True);assert (d/f'NTSC_bank{b}.bin').read_bytes()==(d/f'repeat_bank{b}.bin').read_bytes()
 rb=b''.join((d/f'NTSC_bank{b}.bin').read_bytes() for b in range(4));assert len(rb)==16384 and all(rb[i*4096+0xfc0:(i+1)*4096]==reference[i*4096+0xfc0:(i+1)*4096] for i in range(4));(d/'SLUICE_PANIC_NTSC.bin').write_bytes(rb);(d/'source.diff').write_text(''.join(diff));records[name]={'sha256':sha(rb),'base_sha256':sha(reference),'bank_changes':[sum(a!=b for a,b in zip(rb[i*4096:(i+1)*4096],reference[i*4096:(i+1)*4096])) for i in range(4)],'diff_vs_E1E':[sum(a!=b for a,b in zip(rb[i*4096:(i+1)*4096],(E/'SLUICE_PANIC_NTSC.bin').read_bytes()[i*4096:(i+1)*4096])) for i in range(4)],'repeat_equal':True,'f6_tail_equal':True}
 if name=='BASE_REBUILD':assert rb==reference
 print(name,records[name])
(out/'identity.json').write_text(json.dumps(records,indent=2))
