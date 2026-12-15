#!/usr/bin/env python3
# Diagnostic, disposable ROM mutation; never save or distribute as candidate.
from directed_cpu import *
m=prepare(); addr=sym['AddScore']; assert m[addr]==0xf8
m[addr]=0xd8 # SED -> CLD: binary addition instead of BCD.
setscore(m,99);put(m,'addLo',0x25);put(m,'addMid',0)
c,_,_=call(m,'AddScore'); observed=score(m)
assert m[sym["score"]:sym["score"]+3]!=pack(124)
print('MUTANT_REJECTED', '99+25 expected 124', 'decoded score',observed,'raw BCD bytes',m[sym['score']:sym['score']+3])
