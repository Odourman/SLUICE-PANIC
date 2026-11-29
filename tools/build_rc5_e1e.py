#!/usr/bin/env python3
"""E1E native source cleanup, with historical E1D generator kept intact.
Run from repository root: python tools/build_rc5_e1e.py build/e1e
Only NTSC is a candidate; E1D generator also builds PAL for historical baseline.
"""
from pathlib import Path
import hashlib, json, re, subprocess, sys
BASE_SHA="37254135026e805cc74bf8e66bfb513312f929e23054eb8e00e55a7ba62c4a28"
# Half-open physical bank address ranges. Preserve E1D fill ($FF).
RANGES={0:[],1:[(0xf52a,0xf545),(0xf55e,0xf565),(0xf950,0xf982)],
        2:[(0xf2bf,0xf2e7)],3:[(0xf000,0xf185)]}
def sha(b): return hashlib.sha256(b).hexdigest()
def once(s,pattern,replacement):
    s,n=re.subn(pattern,replacement,s,flags=re.M)
    assert n==1,(pattern,n)
    return s
def cleanup(bank,s):
    if bank==1:
        s=once(s,r"^ObjColor: .*?\nObjectSize: .*?\nObjectOffset: .*?$",
               "    ; Reserved: obsolete kind-indexed tables, replaced by E1D FC/FD/FE tables.\n    ds 27,$FF")
        s=once(s,r"^ObjectTable: .*?$","    ; Reserved: old pointer lookup, replaced by objectPtr.\n    ds 7,$FF")
        s=once(s,r"^digits:\n(?:    \.byte [^\n]+\n){10}","    ; Reserved: obsolete digit bitmaps; keep CargoAlt at F982.\n    ds 50,$FF\n")
    elif bank==2:
        s=once(s,r"^Title1: .*?\nTitle2: .*?\nTitle3: .*?\nTitle4: .*?\nExpert1: .*?\nExpert2: .*?\nExpert3: .*?\nExpert4: .*?$",
               "    ; Reserved: old title glyph tables; active DTxt tables are in bank1.\n    ds 40,$FF")
        s=once(s,r"^LocalBlastPtr:","; Retained legacy bytes: prior bus traces include dummy reads; no change.\nLocalBlastPtr:")
    elif bank==3:
        s=once(s,r"^Present:\n[\s\S]*?(?=^BankUsedEnd:)",
               "; Legacy presentation removed: no incoming F6Presentation call.\n; Keep reset entry, all common trampolines, vectors, and original padding.\n    ds $185,$FF\n\n")
    return s
def symbols(p):
    return {n:int(v,16) for n,v in re.findall(r"^\s*(\w+)\s+([0-9a-fA-F]{4})\b",p.read_text(),re.M)}
def check(base,out):
    original=(base/"SLUICE_PANIC_NTSC.bin").read_bytes()
    assert len(original)==16384 and sha(original)==BASE_SHA
    banks=[]; report=[]
    for b in range(4):
        old=(base/f"NTSC_bank{b}.bin").read_bytes()
        new=(out/f"NTSC_bank{b}.bin").read_bytes()
        assert len(old)==len(new)==4096
        assert old==original[b*4096:(b+1)*4096]
        permitted={i-0xf000 for lo,hi in RANGES[b] for i in range(lo,hi)}
        diff={i for i,(a,c) in enumerate(zip(old,new)) if a!=c}
        assert diff<=permitted,(b,sorted(diff-permitted))
        assert all(new[i]==255 for i in permitted)
        assert old[0xfc0:]==new[0xfc0:]
        osy=symbols(base/f"NTSC_bank{b}.sym"); nsy=symbols(out/f"NTSC_bank{b}.sym")
        assert all(osy[k]==v for k,v in nsy.items() if k in osy)
        removed={k:v for k,v in osy.items() if k not in nsy}
        assert all(v-0xf000 in permitted for v in removed.values()),(b,removed)
        report.append(dict(bank=b,sha256=sha(new),changed=len(diff),ranges=RANGES[b],removed_symbols=removed))
        banks.append(new)
    rom=b"".join(banks)
    assert len(rom)==16384 and rom!=original
    (out/"FISH_SLUICE_RC5_E1E_NTSC.bin").write_bytes(rom)
    (out/"SLUICE_PANIC_NTSC.bin").write_bytes(rom)
    (out/"NTSC.sym").write_bytes((out/"NTSC_bank0.sym").read_bytes())
    result=dict(baseline_sha256=sha(original),candidate_sha256=sha(rom),size=len(rom),banks=report,
                total_changed=sum(x["changed"] for x in report))
    (out/"diff.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    out=Path(sys.argv[1] if len(sys.argv)>1 else "build/e1e").resolve()
    base=out.parent/(out.name+"_baseline")
    out.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,"tools/build_rc5_e1d.py",str(base)],check=True)
    for b in range(4):
        source=out/f"bank{b}.asm"
        source.write_text(cleanup(b,(base/f"bank{b}.asm").read_text()))
        stem=out/f"NTSC_bank{b}"
        subprocess.run(["dasm",str(source),"-f3","-DTV=0",f"-o{stem}.bin",f"-l{stem}.lst",f"-s{stem}.sym"],check=True)
    check(base,out)
