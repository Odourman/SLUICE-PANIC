"""Conservative opcode-based longest path; finite loop counts and source invariants explicit.
Does not assign precise cost to WSYNC; separately budget fixed phase waits."""
import sys,pathlib,re,json,functools
base=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);rom=(base/'SLUICE_PANIC_NTSC.bin').read_bytes();BR=set('bcc bcs beq bmi bne bpl bvc bvs'.split());RMW=set('inc dec asl lsr rol ror'.split());ST=set('sta stx sty'.split());OPS=set('adc and asl bcc bcs beq bit bmi bne bpl brk bvc bvs clc cld cli clv cmp cpx cpy dec dex dey eor inc inx iny jmp jsr lda ldx ldy lsr nop ora pha php pla plp rol ror rti rts sbc sec sed sei sta stx sty tax tay tsx txa txs tya'.split())
I={};S={}
for b in range(4):
 for n,v in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',(base/f'NTSC_bank{b}.sym').read_text(),re.M):S[b,n]=int(v,16)
 for l in (base/f'NTSC_bank{b}.lst').read_text().splitlines():
  m=re.match(r'^\s*\d+\s+([fF][0-9a-fA-F]{3})\s+((?:[0-9a-fA-F]{2}(?:\s+|$)){1,3})\s*([a-zA-Z]{3})\s*(.*)$',l)
  if not m or m[3].lower() not in OPS:continue
  pc=int(m[1],16);bs=bytes.fromhex(m[2]);op=m[3].lower();arg=m[4].split(';')[0].strip().replace(' ','').replace('\t','');assert rom[b*4096+pc-0xf000:b*4096+pc-0xf000+len(bs)]==bs
  I[b,pc]=(op,arg,bs)
def cost(op,arg,bs):
 n=len(bs);index=arg.endswith((',x',',y'));ind=arg.startswith('(')
 if op in ('jsr','rts','rti'):return 6
 if op=='jmp':return 5 if ind else 3
 if op in BR:return 2
 if op in ('pha','php'):return 3
 if op in ('pla','plp'):return 4
 if n==1 or arg.startswith('#'):return 2
 if ind:return 6 # indirect-Y read page crossing included
 if op in RMW:return (5 if n==2 else 6)+int(index)
 if index:
  if n==2:return 4
  if op in ST:return 5
  # Exact max indexed ranges for tables known to be within a page; otherwise pessimistic +1.
  name=arg.rsplit(',',1)[0]; hi={'ObjectSize':8,'ObjectOffset':8,'ObjColor':8,'FishColors':7,'BombRowColor':9,'Masks':3,'KeeperTable':2,'CollapseStart':3,'WaterThemes':3,'BasePtr':8,'AltPtr':2,'CollapseBlastPtr':15,'LocalBlastPtr':15,'EventFreq':9,'EventCtrl':9,'EventLen':9,'CollapseNoiseFreq':15,'CollapseNoiseVol':15,'InputFreq':2,'InitialDelay':3,'E1MidGaps':3,'E1LateGap':3,'E1BGap':16,'E1BBoost':15,'E1DSize':255,'E1DOffset':255,'E1DColors':255,'E1DBlockedPtr':7,'E1CBombBlastPtr':15,'Times5':9,'DTimes5':9,'LivesL':3,'LivesR':3,**{f'DTxt{j}':39 for j in range(6)}}.get(name)
  return 4 if hi is not None and (int.from_bytes(bs[1:],'little')&255)+hi<=255 else 5
 return 3 if n==2 else 4
# Identify all backward edges within analysed routines; limits are per invocation.
loop_names={'ObjectLoop':3,'B1ExistingBonus':3,'ClearObjLoop':3,'C1CollapseSlots':3,'PrepRow':4,'ArtLoop':3}
def path(b,start,limits,max_arrivals=None,max_spawns=None,dirty_forced=False,refine=False):
 loop_keys=tuple(sorted(limits));index={v:i for i,v in enumerate(loop_keys)}
 @functools.lru_cache(None)
 def rec(pc,counts,arr,spawn,selected=False,mistake=False):
  if refine and b==0:
   if pc==0xf181:selected=True # fresh SELECT sets mode zero; no active movement/toggle before returning
   if selected and pc in (S[b,"Movement"],S[b,"Toggle"]):return None
   if pc==S[b,"Mistake"]:mistake=True
  if max_arrivals is not None and pc==S.get((b,'LongBranch10'),-1):
   arr+=1
   if arr>max_arrivals:return None
  if max_spawns is not None and pc==S.get((b,'SpawnReady'),-1):
   spawn+=1
   if spawn>max_spawns:return None
  op,arg,bs=I[b,pc];nxt=pc+len(bs);c=cost(op,arg,bs)
  if op=='rts':return (c,[pc])
  if op=='jsr':
   target=int.from_bytes(bs[1:],'little');sub=path(b,target,limits,max_arrivals,max_spawns,dirty_forced=refine and mistake and target==S.get((b,"CountOutcome")),refine=refine);r=rec(nxt,counts,arr,spawn,selected,mistake)
   return None if r is None else (c+sub[0]+r[0],[pc]+sub[1]+r[1])
  opts=[]
  if op in BR:
   dest=nxt+int.from_bytes(bs[1:],'little',signed=True);opts=[(nxt,0),(dest,1+int(nxt>>8!=dest>>8))]
  elif op=='jmp':opts=[(int.from_bytes(bs[1:],'little'),0)]
  else:opts=[(nxt,0)]
  results=[]
  for dest,pen in opts:
   if refine and b==0:
    # Branches immediately after known nonzero loads. Dirty bit0 is ORed by Mistake before CountOutcome.
    if pc in (0xf1f6,0xf394,0xf459) and dest==nxt:continue
    if dirty_forced and pc==0xf4c1 and dest==nxt:continue
   cc=counts
   if dest<=pc and not ((b==0 and pc>=S[b,'E1BSpawn'] and dest in {S[b,n] for n in ('E1BExpertSpawn','SetGap','BaseStep','E1BSpeedCompareDone','ObjectsDone','NextObject','Random')}) or (b==2 and pc>=S[b,'E1DBlockedBomb'] and dest==S[b,'ArtStore'])):
    if dest not in index:raise RuntimeError((b,hex(pc),hex(dest),op,arg))
    idx=index[dest];v=counts[idx]
    if v>=limits[dest]:continue
    cc=counts[:idx]+(v+1,)+counts[idx+1:]
   r=rec(dest,cc,arr,spawn,selected,mistake)
   if r is not None:results.append((c+pen+r[0],[pc]+r[1]))
  return max(results,key=lambda x:x[0]) if results else None
 return rec(start,(0,)*len(loop_keys),0,0)
# Python recursive path length can exceed default.
sys.setrecursionlimit(15000)
def lim(b):return {S[b,n]:c for n,c in loop_names.items() if (b,n) in S}
results={}
for name,b,label,arr,spawn in [('OS_natural',0,'Update',1,1),('OS_four_arrivals',0,'Update',4,1),('HUD',2,'PrepareHUD',None,None)]:
 try:
  r=path(b,S[b,label],lim(b),arr,spawn,refine=True); results[name]={'cycles':r[0],'path':[f'{pc:04x} {I[b,pc][0]} {I[b,pc][1]}' for pc in r[1]],'limits':{hex(k):v for k,v in lim(b).items()},'arrivals':arr,'spawn':spawn};print(name,r[0])
 except Exception as e:results[name]={'error':str(e)};print(name,'ERROR',e)
(out/'wcet.json').write_text(json.dumps(results,indent=2))
# Explore visible segment CFG, restarting the CPU-cycle budget at each WSYNC.
# All loops other than LanePos contain WSYNC, so merged segment states converge.
# Restrict LanePos to <=8 taken branches (pos<=131 before subtracting an offset).
from collections import deque
b=1; end=S[b,'DOverscan']; back=S[b,'LanePos']; seen={}; queue=deque(); maxima=[]; rejected=[]
for label in ['DNormalGate','DAltEntry']:
 queue.append((S[b,label],(),0,0,[]))
while queue:
 pc,stack,loop,elapsed,route=queue.popleft()
 if pc==end:continue
 key=(pc,stack,loop)
 if seen.get(key,-1)>=elapsed:continue
 seen[key]=elapsed
 op,arg,bs=I[b,pc]; nxt=pc+len(bs); cc=cost(op,arg,bs); total=elapsed+cc; route=route+[pc]
 if op in ST and arg=='WSYNC':
  maxima.append((total,route));total=0;loop=0;route=[]
 if total>250:raise RuntimeError(('unexpected non-WSYNC loop',pc,route))
 if op=='jsr':queue.append((int.from_bytes(bs[1:],'little'),stack+(nxt,),loop,total,route));continue
 if op=='rts':
  if not stack:raise RuntimeError(('unmatched RTS',pc))
  queue.append((stack[-1],stack[:-1],loop,total,route));continue
 if op in BR:
  dest=nxt+int.from_bytes(bs[1:],'little',signed=True);opts=[(nxt,0),(dest,1+int(nxt>>8!=dest>>8))]
 elif op=='jmp':opts=[(int.from_bytes(bs[1:],'little'),0)]
 else:opts=[(nxt,0)]
 for dest,pen in opts:
  lp=loop
  if dest==back and dest<pc:
   if lp>=8:continue
   lp+=1
  queue.append((dest,stack,lp,total+pen,route))
maxv=max(maxima,key=lambda x:x[0]);results['visible_segments']={'max_cycles':maxv[0],'route':[f'{pc:04x} {I[b,pc][0]} {I[b,pc][1]}' for pc in maxv[1]],'explored_states':len(seen),'terminal_wsync_observations':len(maxima),'over_76':sum(x[0]>76 for x in maxima)};print('visible',results['visible_segments']);(out/'wcet.json').write_text(json.dumps(results,indent=2))
