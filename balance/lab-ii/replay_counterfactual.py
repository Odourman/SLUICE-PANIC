import sys, pathlib, hashlib, gzip, json, numpy as np, collections, ctypes as C
from fairness_v2 import ROOT, LAB, load, events
sys.path.insert(0,str(LAB/'pach/tools')); from stella_libretro import Core
OUT=ROOT/'checkpoint'; SO=LAB/'health/cores/stella_closure.so'; assert hashlib.sha256(SO.read_bytes()).hexdigest()=='33010108ad251e51ccea94089bfa5d94753acc6453f92db8b5e9c8126cf15fdd'
def keys(mask):return {i for i in range(16) if mask&(1<<i)}
def main():
 ix=int(sys.argv[1]);out=OUT/f'replay_{ix}';out.mkdir(exist_ok=True)
 if ix==-1:
  data=np.frombuffer(gzip.decompress((LAB/'runs/E1E_0_replay_0/states.bin.gz').read_bytes()),np.uint8).reshape(-1,130);rom=LAB/'native_base/FISH_SLUICE_RC5_E1E_NTSC.bin';st=en=len(data);rep={}
 else:
  w=json.loads((OUT/'counterfactual_inputs.json').read_text())[ix];st,en=w['start'],w['end'];rep={int(k):v for k,v in w['mask'].items()};data=load('FLOW',1);rom=LAB/'FLOW_OPT/FLOW_OPT.bin'
 c=Core(str(SO),str(rom),out,0);s=data[:,2:];prebad=[];loss=[];diff=[];rows=[];matches=0;combined=0;actions=0;prev=None
 for f in range(min(en+1,len(data))):
  mask=int(data[f,0])+256*int(data[f,1]) if f<st else rep.get(f,0)
  c.run(keys(mask),f);r=c.memory();r0=np.frombuffer(r,np.uint8)
  if f<st:
   matches+=r[:91]==data[f,2:93].tobytes()
   if r[:91]!=data[f,2:93].tobytes() and len(prebad)<10:prebad.append(f)
  else:
   combined+=bool(mask&1 and mask&48);actions+=bool(mask)
   rows.append((mask,r));
   if prev is not None and r[1]<prev[1]:loss.append(f)
   if r[0]!=1 or not np.array_equal(r0[[0,1,2,5,6,11,12,13,14,15,16,17,18,19,20,21,22,23,24,69,70,72,73,86]],s[f, [0,1,2,5,6,11,12,13,14,15,16,17,18,19,20,21,22,23,24,69,70,72,73,86]]):
    if len(diff)<20:diff.append(f)
  prev=r
 c.close(); (out/'states.bin.gz').write_bytes(gzip.compress(b''.join(m.to_bytes(2,'little')+r for m,r in rows)))
 res={'index':ix,'start':st,'end':en,'prefix_ram_matches':matches,'prefix_mismatch_examples':prebad,'life_losses':loss,'trajectory_mismatch_examples':diff,'combined_pulses':combined,'nonneutral_pulses':actions,'rom_sha':c.info['rom_sha256'],'end_level':prev[5],'end_lives':prev[1]};(out/'result.json').write_text(json.dumps(res,indent=2));print(res,flush=True)
 assert not prebad and matches==st and not loss and not diff
if __name__=='__main__':main()
