#!/usr/bin/env python3
"""Bounded instruction-to-byte RAM cross references; excludes implicit stack/pointer targets.
Index bounds 0..3 object arrays; 0..4 HUD rows; reset clear 0..255. Those bounds
are conditional on valid program states; all indirect targets are separate.
"""
import pathlib,csv,re,collections,sys
from py65.devices.mpu6502 import MPU
root=pathlib.Path('static'); rows=list(csv.DictReader(open('work/closure/instructions.tsv'),delimiter='\t')); declarations=list(csv.DictReader((root/'PREFLIGHT_RAM_DECLARATIONS.tsv').open(),delimiter='\t'));owners={}
for d in declarations:
 if d['name'] in ('ramEnd','digit','UNALLOCATED','STACK_RESERVE'):continue
 a=int(d['start_hex'],16);n=int(d['bytes'])
 for i in range(n):owners[a+i]=d['name']+(f'+{i}' if n>1 else '')
refs=collections.defaultdict(list);miss=[]
for z in rows:
 v=bytes.fromhex(z['bytes']);op=z['op'];mode=MPU.disassemble[v[0]][1];arg=z['arg']; read=op not in ('sta','stx','sty');write=op in ('sta','stx','sty','inc','dec','asl','lsr','rol','ror')
 if mode in ('zpg','zpx','zpy','inx','iny') and len(v)==2:base=v[1]
 elif mode in ('abs','abx','aby') and len(v)==3:base=v[1]+256*v[2]
 else:continue
 if mode in ('inx','iny'):
  for a in (base,(base+1)&255):
   if a in owners:refs[a].append((z['bank'],z['line'],'pointer-read',arg))
  continue
 if mode in ('zpx','zpy','abx','aby'):
  if re.match(r'^\$00\s*,\s*x',arg,re.I):indexes=range(256)
  elif re.match(r'^(kind|pos|delay|objectPtr)\s*,',arg,re.I):indexes=range(4)
  elif re.match(r'^h[1-4]\s*,',arg,re.I):indexes=range(5)
  elif re.match(r'^(HMP0|RESP0)\s*,',arg,re.I):indexes=(0,1,4)
  else:
   # addresses outside RAM may alias TIA or ROM, omit unless indexes could enter RAM
   potential=[((base+i)&(255 if mode in ('zpx','zpy') else 65535)) for i in range(256)]
   if any(x in owners for x in potential):miss.append({k:z[k] for k in ('bank','line','addr','op','arg')})
   continue
 else:indexes=(0,)
 for i in indexes:
  a=(base+i)&(255 if mode in ('zpx','zpy') else 65535)
  if a in owners:refs[a].append((z['bank'],z['line'],('R' if read else '')+('W' if write else ''),arg))
with open('work/final/ram_byte_matrix.tsv','w',newline='') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(['address','declared_owner','read_sites_bank_line','write_sites_bank_line','conditional_index_bounds'])
 for a,name in sorted(owners.items()):
  rr=refs[a];r=sorted({f'{b}:{l}' for b,l,k,_ in rr if 'R' in k or k=='pointer-read'});wr=sorted({f'{b}:{l}' for b,l,k,_ in rr if 'W' in k});w.writerow([f'{a:02X}',name,','.join(r),','.join(wr),'object X/Y<=3; HUD Y<=4; reset X unrestricted'])
print('allocated_byte_rows',len(owners),'with_read_refs',sum(any('R' in z[2] or z[2]=='pointer-read' for z in refs[a]) for a in owners),'with_write_refs',sum(any('W' in z[2] for z in refs[a]) for a in owners),'unknown_index_operands',len(miss))
for m in miss:print(m)
