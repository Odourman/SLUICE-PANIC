#!/usr/bin/env python3
"""Check emitted instruction bytes and relative branches against four actual ROM banks.
Uses DASM line metadata plus source instruction mnemonics. No reachability or timing claim.
"""
import re,sys,csv,json,pathlib
from py65.devices.mpu6502 import MPU
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
ops={x[0].lower() for x in MPU.disassemble if x[0]!='???'}
branches={'bpl','bmi','bvc','bvs','bcc','bcs','bne','beq'}
rows=[];bad=[];cross=[]
for b in range(4):
 p=root/f'candidate/a/NTSC_bank{b}.lst';rom=(root/f'candidate/a/NTSC_bank{b}.bin').read_bytes();src=(root/f'candidate/a/bank{b}.asm').read_text().splitlines(); syms={m[1].lower():int(m[2],16) for line in (root/f'candidate/a/NTSC_bank{b}.sym').read_text().splitlines() if (m:=re.match(r'^\s*(\w+)\s+([0-9a-fA-F]{4})\b',line))}
 for line in p.read_text().splitlines():
  m=re.match(r'^\s*(\d+)\s+([0-9a-fA-F]{4})(?=\s)\s+((?:[0-9a-fA-F]{2}(?:\s+|$)){1,3})(.*)$',line)
  if not m:continue
  no=int(m[1]);addr=int(m[2],16)
  if no<1 or no>len(src) or not 0xf000<=addr<=0xffff:continue
  s=src[no-1].split(';',1)[0].strip();q=re.match(r'^([a-zA-Z]{3})\s*(.*)$',s)
  if not q or q[1].lower() not in ops:continue
  op=q[1].lower();arg=q[2].strip(); bs=bytes.fromhex(m[3]);real=rom[addr-0xf000:addr-0xf000+len(bs)]
  decoded=MPU.disassemble[bs[0]][0].lower(); ok=bs==real and decoded==op
  row={'bank':b,'line':no,'addr':f'{addr:04X}','bytes':bs.hex(),'op':op,'arg':arg,'status':'PASS' if ok else 'FAIL'}
  if not ok:bad.append({**row,'rom':real.hex(),'decoded':decoded})
  if op in branches and len(bs)==2:
   target=(addr+2+(bs[1] if bs[1]<128 else bs[1]-256))&65535
   label=arg.lower(); expected=syms.get(label)
   row.update(target=f'{target:04X}',target_sym=f'{expected:04X}' if expected is not None else 'UNRESOLVED',page_cross=(addr+2)>>8!=target>>8)
   if expected is None or expected!=target:bad.append({'branch':row})
   if row['page_cross']:cross.append(row)
  rows.append(row)
with (out/'instructions.tsv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['bank','line','addr','bytes','op','arg','status','target','target_sym','page_cross'],delimiter='\t',extrasaction='ignore');w.writeheader();w.writerows(rows)
summary={'instructions':len(rows),'by_bank':{str(i):sum(x['bank']==i for x in rows) for i in range(4)},'branches':sum('target' in x for x in rows),'branches_page_cross':len(cross),'failures':len(bad),'failure_details':bad[:30],'limits':'instruction rows in DASM listings only; labels/data/indirect accesses and runtime coverage not proven'}
(out/'listing_summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary));sys.exit(bool(bad))
