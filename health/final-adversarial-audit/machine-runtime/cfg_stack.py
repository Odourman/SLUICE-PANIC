#!/usr/bin/env python3
"""Conservative nondeterministic 6502 control flow with F6 direct BIT hotspots.
All branch outcomes explored; no flags/RAM feasibility. No indirect jumps/interrupts/stack pushes accepted.
"""
import csv,collections,json,sys,pathlib
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]); r=list(csv.DictReader((out/'instructions.tsv').open(),delimiter='\t')); mp={(int(z['bank']),int(z['addr'],16)):z for z in r}; work=collections.deque();seen=set();errors=[];maxdepth=0;maxpath=[]; visits=[set() for _ in range(4)];edges=collections.Counter(); arrivals=[]
for b in range(4):work.append((b,0xffc0,(),()))
while work:
 bank,pc,stack,path=work.popleft();key=(bank,pc,stack)
 if key in seen:continue
 seen.add(key)
 if len(stack)>12:errors.append(('depth limit',bank,hex(pc)));continue
 z=mp.get((bank,pc))
 if not z:errors.append(('missing instruction',bank,hex(pc),stack));continue
 visits[bank].add(pc);raw=bytes.fromhex(z['bytes']);op=z['op']; nxt=(pc+len(raw))&65535; nbank=bank;path=path+((bank,pc,op),)
 if len(stack)>maxdepth:maxdepth=len(stack);maxpath={'current_bank':bank,'current_pc':hex(pc),'return_addresses':[hex(x) for x in stack]}
 if op in {'pha','php','pla','plp','brk','rti','tsx'}:errors.append(('unsupported',bank,hex(pc),op));continue
 if op=='txs' and stack:errors.append(('txs with active return frames',bank,hex(pc)));continue
 if op=='bit' and len(raw)==3:
  a=raw[1]+256*raw[2]
  if 0xfff6<=a<=0xfff9:nbank=a-0xfff6;edges[(bank,nbank)]+=1
 if op=='rts':
  if not stack:errors.append(('empty return',bank,hex(pc)));continue
  dest=stack[-1]; work.append((nbank,dest,stack[:-1],path));continue
 if op=='jsr':
  if len(raw)!=3:errors.append(('weird jsr',bank,hex(pc)));continue
  dest=raw[1]+256*raw[2];work.append((nbank,dest,stack+(nxt,),path));continue
 if op=='jmp':
  if len(raw)!=3 or raw[0]!=0x4c:errors.append(('indirect jmp',bank,hex(pc)));continue
  dest=raw[1]+256*raw[2];work.append((nbank,dest,stack,path));continue
 if op in {'bpl','bmi','bvc','bvs','bcc','bcs','bne','beq'}:
  work.append((nbank,int(z['target'],16),stack,path));work.append((nbank,nxt,stack,path));continue
 work.append((nbank,nxt,stack,path))
summary={'states':len(seen),'instructions_reached_overapprox':{str(i):len(visits[i]) for i in range(4)},'max_jsr_depth_overapprox':maxdepth,'stack_bytes':2*maxdepth,'sp_if_initial_ff':hex(255-2*maxdepth),'deepest_state':maxpath,'bank_switch_edges':{f'{a}->{b}':v for (a,b),v in edges.items()},'errors':len(errors),'sample_errors':errors[:10],'assumptions':['6507 no IRQ/NMI','legal entry only through F6Boot','all branches nondeterministic','no data-dependent writes corrupt control flow or return addresses','explicit BIT hotspots only; other hotspot access separately audited','no loops changing the stack except modeled JSR/RTS'],'not_proven':'reachability, RAM indexes, bus dummy reads, cycle timing and physical F6 behavior'}
(out/'cfg_stack.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary));sys.exit(bool(errors))
