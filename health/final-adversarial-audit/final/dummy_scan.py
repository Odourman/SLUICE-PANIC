#!/usr/bin/env python3
"""Conservative page-cross dummy addresses for abs,X/abs,Y instructions.
Does not validate actual hardware phase or unspecified illegal opcodes.
"""
import csv,json
from py65.devices.mpu6502 import MPU
hits=[]; examined=0
for z in csv.DictReader(open('work/closure/instructions.tsv'),delimiter='\t'):
 v=bytes.fromhex(z['bytes']);mode=MPU.disassemble[v[0]][1]
 if len(v)!=3 or mode not in ('abx','aby'):continue
 a=v[1]+256*v[2];examined+=1
 poss=[i for i in range(256) if (((a&0xff00)|((a+i)&255))&0x1fff) in (0x1ff6,0x1ff7,0x1ff8,0x1ff9)]
 if poss:hits.append({'bank':z['bank'],'addr':z['addr'],'operand':z['arg'],'indices':poss})
print(json.dumps({'examined_abs_indexed':examined,'conservative_dummy_hotspot_candidates':hits,'conditional':'all X/Y 0..255, all rows not reachability; indirect indexed pointer F900..F9EF separately; no cycle-level model'}))
assert not hits
