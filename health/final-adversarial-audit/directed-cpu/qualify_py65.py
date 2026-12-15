#!/usr/bin/env python3
# Bounded diagnostic model checks only; not an Atari hardware or TIA qualification.
from py65.devices.mpu6502 import MPU
n=0
for a in range(100):
 for b in range(100):
  for carry in (0,1):
   mem=[0]*65536;mem[0x200:0x203]=[0x69,(b//10)*16+b%10,0x00]
   c=MPU(memory=mem,pc=0x200);c.a=(a//10)*16+a%10;c.p=0x28|carry;c.step(); s=a+b+carry
   assert c.a==((s%100//10)*16+s%10) and bool(c.p&1)==(s>=100),(a,b,carry,c.a,c.p)
   n+=1
print('ADC_BCD_VALID_INPUT',n,'PASS')
# Sensitivity: an intentionally incorrect binary ADC model must not pass BCD oracle.
false_accepts=0
for a in range(100):
 for b in range(100):
  x=(a//10)*16+a%10; y=(b//10)*16+b%10; bad=(x+y)&255; s=a+b
  if bad==((s%100//10)*16+s%10) and bool(x+y>255)==(s>=100):false_accepts+=1
assert false_accepts<10000
print('NEGATIVE_CONTROL_BINARY_ADC_REJECTS',10000-false_accepts,'OF 10000')
