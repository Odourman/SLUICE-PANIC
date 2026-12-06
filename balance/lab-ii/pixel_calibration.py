import sys, pathlib, numpy as np, json, collections
from fairness_v2 import ROOT,LAB,load
sys.path.insert(0,str(LAB/'pach/tools'));from stella_libretro import Core
out=ROOT/'checkpoint/pixel_calibration';out.mkdir(exist_ok=True)
c=Core(str(LAB/'health/cores/stella_closure.so'),str(LAB/'FLOW_OPT/FLOW_OPT.bin'),out,0);d=load('FLOW',1);seen=0
for f,row in enumerate(d[:1000]):
 mask=int(row[0])+256*int(row[1]);c.run({i for i in range(16) if mask&(1<<i)},f);r=c.memory()
 if f%100==50 and r[0]==1:
  print(f,c.width,c.height,c.pitch,c.pixfmt,'state',list(r[:23]));c.snapshot(f)
  pix=np.frombuffer(c.pixels,np.uint8).reshape(c.height,c.pitch)[:,:c.width*4].reshape(c.height,c.width,4)[:,:,:3][:,:,::-1];np.save(out/f'frame{f}.npy',pix)
c.close()
