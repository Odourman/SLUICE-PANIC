"""Source-level FLOW balance with constant-time page-aligned motion lookup.
Preserve fixed original routine footprints, active kernel/audio/HUD banks and original RAM."""
from pathlib import Path
import subprocess,hashlib,re,json,shutil,sys,os
if not __debug__ or sys.flags.optimize or os.environ.get("PYTHONOPTIMIZE"):
    raise SystemExit("Run without Python optimization")
P=Path(__file__).resolve().parent;base=P/'native_base';s=(base/'bank0.asm').read_text();out=P/'FLOW_OPT';out.mkdir(exist_ok=True)
def rep(pattern,replacement):
 global s
 s,n=re.subn(pattern,replacement,s,flags=re.S|re.M);assert n==1,(pattern,n)
rep(r'Moving:\n.*?(?=    IF \(\*-Moving\)>58)', '''Moving:
    lda speed
    sta stepSpeed
    lda variant
    beq E1BRClassicJump
    ; Level mask selects one of the preserved FLOW phase patterns.
    ldy level
    lda FlowExpertLevelMask,y
    ldy motionPhase
    and FlowPhaseFlags,y
    beq BaseStep
    inc stepSpeed
    jmp BaseStep
E1BRClassicJump:
    jmp E1BClassicMoving
''')
rep(r'E1BClassicSpawn:\n.*?(?=E1BClassicMoving:)', '''E1BClassicSpawn:
    ldy level
    lda FlowClassicGap,y
    jmp SetGap
    ds 6,$EA
''')
rep(r'E1BClassicMoving:\n.*?(?=E1BFaster:)', '''E1BClassicMoving:
    ldy level
    lda motionPhase
    and #7
    cmp FlowClassicBoost,y
    bcs FlowClassicDone
    inc stepSpeed
FlowClassicDone:
    jmp BaseStep
    ds 6,$EA
''')
rep(r'    lda E1LateGap,y\n    jmp SetGap\nE1MidGap:', '    jmp BalanceExpertGap\n    ds 3,$EA\nE1MidGap:')
# Full 256-entry tables: Y index never crosses page. Values are independently
# expanded from FLOW's source-derived stage curve, including forced low levels.
gaps0=[24,24,24,24,24,24,22,22,20,20,18,18,16,16,14,14];boost0=[0,0,0,0,0,1,2,3,4,5,6,0,1,2,2]
gaps=[gaps0[l] if l<16 else 12 if l<32 else 11 if l<64 else 10 for l in range(256)]
boost=[boost0[l] if l<15 else 3 if l<32 else 4 if l<96 else 5 for l in range(256)]
mask=[0 if l<4 or 7<=l<9 else 4 if l<7 else 1 if l<13 else 8 if l<24 else 16 if l<48 else 32 if l<80 else 64 for l in range(256)]
flags=[(1 if ph%4==0 else 0)|(2 if ph%2==0 else 0)|(4 if ph%2==1 else 0)|(8 if ((ph%2==0) if ph&32 else ph%4==0) else 0)|(16 if ph%8<4 else 0)|(32 if ph%8<5 else 0)|(64 if ph%8<6 else 0) for ph in range(256)]
def old_flow_exp(l,ph):
 if l<9:return 4<=l<7 and ph%2==1
 if l<13:return ph%4==0
 if l<24:return ph%2==0 if ph&32 else ph%4==0
 return ph%8<(4 if l<48 else 5 if l<80 else 6)
assert all(bool(mask[l]&flags[ph])==old_flow_exp(l,ph) for l in range(256) for ph in range(256))
helper='''BalanceExpertGap:
    cmp #24
    bcc BEGOriginal
    cmp #48
    bcc BEGMid
    cmp #80
    bcc BEGLate
    lda BalanceExpertFinal,y
    jmp SetGap
BEGLate:
    lda BalanceExpertLate,y
    jmp SetGap
BEGMid:
    lda BalanceExpertMid,y
    jmp SetGap
BEGOriginal:
    lda E1LateGap,y
    jmp SetGap
BalanceExpertMid: .byte 9,12,10,14
BalanceExpertLate: .byte 8,11,10,12
BalanceExpertFinal: .byte 8,9,10,11
'''
for label,values in [('FlowClassicGap',gaps),('FlowClassicBoost',boost),('FlowExpertLevelMask',mask),('FlowPhaseFlags',flags)]:
 helper+='\n    ALIGN 256\n'+label+':\n'+''.join('    .byte '+','.join(str(x) for x in values[i:i+16])+'\n' for i in range(0,256,16))
s=s.replace('\nBankUsedEnd:\n','\n; Experimental balance tables, page aligned.\n'+helper+'\nBankUsedEnd:\n');(out/'bank0.asm').write_text(s)
for b in range(1,4):shutil.copy2(base/f'bank{b}.asm',out/f'bank{b}.asm')
for b in range(4):subprocess.run([str(P/'kit/bin/dasm'),str(out/f'bank{b}.asm'),'-f3','-DTV=0',f'-o{out}/NTSC_bank{b}.bin',f'-l{out}/NTSC_bank{b}.lst',f'-s{out}/NTSC_bank{b}.sym'],check=True)
old=(base/'FISH_SLUICE_RC5_E1E_NTSC.bin').read_bytes();new=b''.join((out/f'NTSC_bank{b}.bin').read_bytes() for b in range(4));assert len(new)==16384 and new[4096:]==old[4096:] and new[0xfc0:0x1000]==old[0xfc0:0x1000]
(out/'FLOW_OPT.bin').write_bytes(new)
def syms(p):return {k:int(a,16) for k,a in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',p.read_text(),re.M)}
a=syms(base/'NTSC_bank0.sym');b=syms(out/'NTSC_bank0.sym'); moved={k:[a[k],b[k]] for k in a.keys()&b.keys() if a[k]!=b[k]};print('MOVED',moved);assert all(k in ['BankUsedEnd','E1BRClassicJump'] for k in moved),moved
for k in ('FlowClassicGap','FlowClassicBoost','FlowExpertLevelMask','FlowPhaseFlags'):assert b[k]&255==0
report=dict(name='FLOW_OPT',sha256=hashlib.sha256(new).hexdigest(),changed=sum(x!=y for x,y in zip(old,new)),changed_bank0=sum(x!=y for x,y in zip(old[:4096],new[:4096])),bank_used_end=hex(b['BankUsedEnd']),bank_free_before_stub=0xffc0-b['BankUsedEnd'],moved=moved,expert_truth_table_cases=65536)
(P/'flow_opt_identity.json').write_text(json.dumps(report,indent=2));print(report)
