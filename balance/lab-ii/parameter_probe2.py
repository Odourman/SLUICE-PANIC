"""Exhaustive affected tier/phase diagnostic fixtures. Oracle defined independently of ASM bytes."""
import sys,ctypes as C,json,hashlib,pathlib
from agents import ROM,SO,OUT
from fairness_v2 import LAB
sys.path.insert(0,str(LAB/'pach/tools'));from stella_libretro import Core
v=sys.argv[1];out=OUT/'parameters'/v;out.mkdir(parents=True,exist_ok=True);c=Core(str(SO),str(ROM[v]),out,0);mem=(C.c_uint8*128).from_address(c.lib.retro_get_memory_data(2));f=0
for _ in range(8):c.run(set(),f);f+=1
errors=[];moves=spawns=0
# E1E original code; FLOW and targeted alternatives implemented from source-level intended values.
def cb(l):
 if v=='LATE_RAMP':return [0,0,0,0,0,2,2,4,4,6,6,0,0,2,2,3][min(l,15)] if l<48 else 4
 if v=='E1E':return [0,0,0,0,0,2,2,4,4,6,6,0,0,2,2,3][min(l,15)]
 if l<=4:return 0
 if l<=10:return l-4
 if l==11:return 0
 if l==12:return 1
 if l<15:return 2
 if l<32:return 3
 if l<96:return 4
 return 5
def eb(l,ph):
 if l<9:return int(4<=l<7 and ph%2==1)
 if l<13:return int(ph%4==0)
 if v=='LATE_RAMP':return int(ph%2==0 if ph&32 else ph%4==0) if l<32 else int(ph%8<(4 if l<96 else 5))
 if v=='E1E' or l<24:return int(ph%2==0 if ph&32 else ph%4==0)
 return int(ph%8<(4 if l<48 else 5 if l<80 or v=='EXPERT_SPEED' else 6))
def gap(l,mode,ph):
 if not mode:
  if v=='CLASSIC_ONRAMP' and l in range(2,10):return {2:28,3:28,4:28,5:26,6:24,7:24,8:22,9:22}[l]
  if l<=5:return 24
  if l<=7:return 22
  if l<=9:return 20
  if l<=11:return 18
  if l<=13:return 16
  if l<=15:return 14
  if v in ('E1E','LATE_RAMP') or l<32:return 12
  if l<64:return 11
  return 10
 if l<7:return 12
 ix=(ph>>5)&3
 if l<13:return [10,16,10,14][ix]
 if l<24 or v in ('E1E','LATE_RAMP'):return [8,12,16,10][ix]
 if l<48 or v=='EXPERT_GAP':return [9,12,10,14][ix]
 if l<80:return [8,11,10,12][ix]
 return [8,9,10,11][ix]
def prep(l,m,ph,spawn):
 mem[0]=1;mem[1]=3;mem[2]=4;mem[3]=0;mem[4]=0;mem[5]=l;mem[6]=8;mem[7]=0;mem[8:11]=[0]*3
 mem[11:15]=[0,0,0,0] if spawn else [1,0,0,0];mem[15:19]=[40,8,8,8];mem[19:23]=[0,100,100,100];mem[23]=0xa7;mem[24]=0;mem[25:29]=[0]*4;mem[29:38]=[0]*9;mem[69]=1 if l<(7 if m else 11) else 2;mem[70]=(ph-1)&255;mem[72]=0;mem[73]=0 if spawn else 100;mem[86]=m;mem[87]=0;mem[88:91]=[0]*3
for m in (0,1):
 for l in range(1,256):
  for ph in list(range(8))+list(range(32,40)):
   prep(l,m,ph,False);base=int(mem[69]);c.run(set(),f);f+=1;want=base+(int(ph%8<cb(l)) if m==0 else eb(l,ph));got=int(mem[15])-40;moves+=1
   if got!=want:errors.append(['movement',m,l,ph,want,got])
  for ph in [0,32,64,96]:
   prep(l,m,ph,True);c.run(set(),f);f+=1;want=gap(l,m,ph);got=int(mem[73]);spawns+=1
   if got!=want or mem[11] not in (1,2,7):errors.append(['spawn_gap',m,l,ph,want,got,int(mem[11])])
c.close();r=dict(variant=v,movement_cases=moves,spawn_gap_cases=spawns,errors=len(errors),first_errors=errors[:30],sha256=hashlib.sha256(ROM[v].read_bytes()).hexdigest(),scope='Forced RAM diagnostic all 255 levels both variants all phase residues with bit32 states; four phase groups. Not natural reachability.');(out/'result.json').write_text(json.dumps(r,indent=2));print(r);assert not errors
