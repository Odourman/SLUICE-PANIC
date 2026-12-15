#!/usr/bin/env python3
"""Conservative hotspot candidates among absolute memory addressing operands.
Does not infer indirect pointers, bus dummy reads, runtime index ranges or reachability.
"""
import csv,json,sys,pathlib
from py65.devices.mpu6502 import MPU
p=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]); r=csv.DictReader((out/'instructions.tsv').open(),delimiter='\t'); hits=[]; indirect=[]
for z in r:
 v=bytes.fromhex(z['bytes']);op=z['op'];mode=MPU.disassemble[v[0]][1]
 if mode in ('inx','iny','ind'):indirect.append({k:z[k] for k in ('bank','line','addr','op','arg')})
 if len(v)!=3 or mode not in ('abs','abx','aby') or op in ('jmp','jsr'):continue
 a=v[1]+(v[2]<<8); indexes=range(256) if mode in ('abx','aby') else (0,)
 found=[x for x in indexes if ((a+x)&0x1fff) in (0x1ff6,0x1ff7,0x1ff8,0x1ff9)]
 if found:hits.append({'bank':z['bank'],'addr':z['addr'],'op':op,'arg':z['arg'],'mode':mode,'base':hex(a),'possible_indexes':found})
res={'absolute_access_candidates':hits,'indirect_accesses':indirect,'limits':'eventual address only; indirect targets, indexed dummy bus reads and opcode fetch still need independent review'};(out/'hotspot_scan.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps({'candidates':len(hits),'indirect':len(indirect)}))
