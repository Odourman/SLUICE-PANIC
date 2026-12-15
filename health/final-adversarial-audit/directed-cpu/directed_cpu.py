#!/usr/bin/env python3
"""Direct bank-0 CPU probes with synthetic RAM. Not TIA or native emulator.
Run from package directory: PYTHONPATH=. python3 work/directed_cpu.py
py65 f85723378a852b62d2580aec2eb5d7bd5d4111f6; static ZIP and bank hashes checked externally.
"""
import re, json, random, hashlib
from pathlib import Path
from py65.devices.mpu6502 import MPU
p=Path('static/candidate/a'); rom=(p/'NTSC_bank0.bin').read_bytes(); assert hashlib.sha256(rom).hexdigest()=='01f3f118b751313bbd79dc1bfcb9de0d5020f1337b6b8a8b1d4b5ca21de4e924'
sym={m[1]:int(m[2],16) for line in (p/'NTSC_bank0.sym').read_text().splitlines() if (m:=re.match(r'^\s*(\w+)\s+([0-9a-fA-F]{4})\b',line))}
def pack(n): return [(n//(100**i)//10%10)*16+(n//(100**i)%10) for i in range(3)]
def dec(a): return sum(((x>>4)*10+(x&15))*100**i for i,x in enumerate(a))
def prepare():
 mem=[0]*65536;mem[0xf000:0x10000]=rom; mem[0x0280]=0xff;mem[0x0282]=0xff;mem[0x000c]=0x80
 return mem
def call(mem,name,maxsteps=10000):
 c=MPU(memory=mem,pc=sym[name]);c.sp=0xff;c.p=0x20;c.stPushWord(0x4fff); mn=c.sp
 for n in range(maxsteps):
  c.step();mn=min(mn,c.sp)
  if c.pc==0x5000:return c,n+1,mn
 raise Exception(('timeout',name,hex(c.pc)))
def put(mem,k,v,i=0):mem[sym[k]+i]=v
def get(mem,k,i=0):return mem[sym[k]+i]
def score(mem):return dec(mem[sym['score']:sym['score']+3])
def setscore(mem,n):mem[sym['score']:sym['score']+3]=pack(n)
def bcdtests():
 rnd=random.Random(2600); scores=list(range(999000,1000000))+[0,1,24,25,99,100,249,250,499,500,9999,999999]+[rnd.randrange(1000000) for _ in range(5000)]; n=0
 for s in scores:
  for inc in (25,100,250,500):
   m=prepare();setscore(m,s);put(m,'addLo',pack(inc)[0]);put(m,'addMid',pack(inc)[1]);m[0x87]=0x55;m[0x8b]=0xaa
   c,steps,sp=call(m,'AddScore');assert m[sym['score']:sym['score']+3]==pack(min(999999,s+inc)),(s,inc,score(m));assert (c.p&8)==0 and m[0x87]==0x55 and m[0x8b]==0xaa;n+=1
 return n
def run_pair(a,b,lives=3,roundn=8,level=1,score0=0,gates=1):
 m=prepare(); d={'mode':1,'lives':lives,'active':2,'keeper':0,'gates':gates,'level':level,'roundN':roundn,'dirty':0,'speed':1,'phase':0,'rng':0xa7,'variant':0,'fireHeld':0,'resetHeld':0,'selectHeld':0,'oldDir':0,'moveDelay':0,'spawnGap':200,'motionPhase':0}
 for k,v in d.items():put(m,k,v)
 setscore(m,score0)
 for i,k in enumerate((a,b)):put(m,'kind',k,i);put(m,'pos',111,i);put(m,'delay',1,i)
 c,steps,sp=call(m,'Update');return {'kinds_in':[a,b],'score':score(m),'lives':get(m,'lives'),'roundN':get(m,'roundN'),'dirty':get(m,'dirty'),'level':get(m,'level'),'mode':get(m,'mode'),'kind_out':[get(m,'kind',i) for i in range(4)],'best':dec(m[sym['sessionBest']:sym['sessionBest']+3]),'snd_priority':get(m,'priority'),'stack_min':hex(sp),'steps':steps}
if __name__=='__main__':
 n=bcdtests(); print(json.dumps({'type':'bcd','count':n,'status':'pass','flags':'D clear','scope':'injected direct calls; py65, no hardware'}))
 # Gate bit 0 open, gate bit 1 closed: fish/bomb outcomes swap with kind and slot.
 for a,b in [(1,1),(2,2),(7,1),(1,7),(7,2),(2,7),(1,2),(2,1)]:print(json.dumps({'type':'pair',**run_pair(a,b)}))
 for g in (0,3):
  for a,b in [(1,2),(2,1),(7,2),(2,7),(7,1),(1,7)]:print(json.dumps({'type':'ordered_pair','gates':g,**run_pair(a,b,gates=g)}))
 for level in (254,255):
  for lives in (1,2):print(json.dumps({'type':'last_round','input_level':level,'input_lives':lives,**run_pair(2,2,lives,1,level,999950)}))
