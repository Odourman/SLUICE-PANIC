#!/usr/bin/env python3
"""Run the actual isolated CLI against real delivery and disposable tampered copies."""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib as H

ROOT=Path(__file__).resolve().parents[2]
WRAPPER=ROOT/'tools/build_hud_fast_ram2_bcd.py'
def digest(path): return H.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_text())
def write(path,obj): path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def inventory(path): return {f.relative_to(path).as_posix():digest(f) for f in path.rglob('*') if f.is_file() and not f.is_symlink() and f!=path/'manifest.json'}
def mutate(path,index=0):
    b=bytearray(path.read_bytes()); b[index]^=1; path.write_bytes(b)
def reseal(path,bind_receipt=True):
    """Update transport-level bindings, including processes/receipt wherever possible.
    Do not alter the validator or its outside-the-delivery frozen references.
    """
    t=path/'tools.json'; tp=load(t)
    pp=path/'processes.json'; pr=load(pp)
    rp=path/'receipt.json'; rec=load(rp)
    if bind_receipt:
        for record in pr:
            pair=path/record['pair']
            s=pair/f"bank{record['bank']}.asm"
            if s.is_file(): record['input_sha256']=digest(s)
            for k in list(record['outputs']):
                f=pair/k
                if f.is_file(): record['outputs'][k]=digest(f)
                else: record['outputs'].pop(k)
            if (path/record['log']).is_file(): record['stdout_sha256']=digest(path/record['log'])
            record['tool']=tp['tools']['dasm']
            record['profile']=tp['profile']
        write(pp,pr)
        rec['tools_sha256']=digest(t);rec['processes_sha256']=digest(pp)
        rec['profile']=tp['profile']
        if (path/'a/rom.bin').is_file(): rec['rom_sha256']=digest(path/'a/rom.bin')
        for idx in range(4):
            bb=path/f'a/bank{idx}.bin'
            if bb.is_file(): rec['bank_sha256'][idx]=digest(bb)
            ll=path/f'a/bank{idx}.lst'
            if ll.is_file():
                raw=ll.read_bytes(); head,sep,body=raw.partition(b'\n')
                suffix=f'/bank{idx}.asm LEVEL 1 PASS {1 if idx==3 else 2}'.encode()
                if sep and head.startswith(b'------- FILE ') and head.endswith(suffix):
                    rec['normalized_listing_sha256'][idx]=H.sha256(b'------- FILE ROOT'+suffix+sep+body).hexdigest()
                else: rec['normalized_listing_sha256'][idx]=digest(ll)
        write(rp,rec)
    write(path/'manifest.json',inventory(path))
    assert load(path/'manifest.json') == inventory(path)
    if bind_receipt:
        assert load(rp)['tools_sha256']==digest(t) and load(rp)['processes_sha256']==digest(pp)
def main():
    a=argparse.ArgumentParser()
    for p in ('upstream','lane','delivery','alternate','dasm','report'):a.add_argument(p,type=lambda x:Path(x).resolve())
    a.add_argument('--qualified-launcher',type=lambda x:Path(x).resolve(),required=True)
    opt=a.parse_args()
    oid=inventory(opt.delivery)
    results=[]
    def invoke(ident,argv,expect,mode):
        q=subprocess.run([str(x) for x in argv],capture_output=True,text=True,timeout=120)
        output=(q.stdout+q.stderr).strip()
        ok=(q.returncode == (0 if mode=='positive' else 1) and expect in output)
        results.append(dict(id=ident,mode=mode,returncode=q.returncode,expected=expect,actual=output,passed=ok))
        print(f'{ident}\t{mode}\t{q.returncode}\t{ok}\t{output}',flush=True)
        return ok
    cmd=[sys.executable,WRAPPER,'verify',opt.upstream,opt.lane]
    invoke('positive-a',cmd+[opt.delivery],'HUD_FAST_RAM2_BCD_NATIVE_GATE_PASS','positive')
    invoke('positive-b',cmd+[opt.alternate],'HUD_FAST_RAM2_BCD_NATIVE_GATE_PASS','positive')
    def rewrite(path,name,key,value):
        f=path/name; obj=load(f);obj[key]=value;write(f,obj)
    def wrong_header(path):
        f=path/'a/bank1.lst'; data=f.read_bytes(); pos=data.find(b'/bank1.asm LEVEL'); assert pos>=0
        f.write_bytes(data[:pos]+b'/bank0.asm LEVEL'+data[pos+len(b'/bank1.asm LEVEL'):])
    def wrong_origin(path):
        f=path/'a/bank1.lst'; data=f.read_bytes().split(b'\n',1)
        f.write_bytes(b'------- FILE /not-the-proven-origin/bank1.asm LEVEL 1 PASS 2\n'+data[1])
    def wrong_tool(path):
        f=path/'tool-evidence/dasm'; mutate(f,256)
        tp=load(path/'tools.json'); tp['tools']['dasm']['sha256']=digest(f); write(path/'tools.json',tp)
    def wrong_argv(path):
        f=path/'processes.json'; p=load(f);p[0]['argv'][2]='-f2';write(f,p)
    def wrong_cwd(path):
        f=path/'processes.json'; p=load(f);p[0]['cwd']='/wrong';write(f,p)
    def swapped_banks(path):
        b=path/'a/bank0.bin';other=path/'a/bank2.bin';p=b.read_bytes();b.write_bytes(other.read_bytes());other.write_bytes(p)
        (path/'a/rom.bin').write_bytes(b''.join((path/f'a/bank{i}.bin').read_bytes() for i in range(4)))
    tests=[
      ('patch-frozen-id',lambda p:mutate(p/'patches/HUD_FAST.diff',20),'patch identity','rebound'),
      ('patch-sequence-ram2',lambda p:shutil.copyfile(p/'patches/BCD_FAST.diff',p/'patches/RAM2.diff'),'patch identity','rebound'),
      ('candidate-source',lambda p:mutate(p/'a/bank0.asm',20),'source transform','rebound'),
      ('wrong-variant',lambda p:shutil.copyfile(opt.lane/'a/I_MINT_LANE_NTSC.bin',p/'a/rom.bin'),'candidate ROM','rebound'),
      ('changed-rom',lambda p:mutate(p/'b/rom.bin',997),'candidate ROM','rebound'),
      ('wrong-bank-bytes',lambda p:mutate(p/'b/bank2.bin',1200),'frozen native output','rebound'),
      ('bank-order',swapped_banks,'frozen native output','rebound'),
      ('changed-symbol',lambda p:mutate(p/'a/bank2.sym',10),'frozen native output','rebound'),
      ('missing-symbol',lambda p:(p/'a/bank0.sym').unlink(),'No such file or directory','rebound'),
      ('missing-listing',lambda p:(p/'a/bank0.lst').unlink(),'No such file or directory','rebound'),
      ('empty-listing',lambda p:(p/'a/bank0.lst').write_bytes(b''),'listing first line','rebound'),
      ('foreign-listing',lambda p:shutil.copyfile(opt.lane/'a/NTSC_bank2.lst',p/'a/bank2.lst'),'listing source header','rebound'),
      ('modified-listing-body',lambda p:mutate(p/'a/bank1.lst',512),'frozen native output','rebound'),
      ('wrong-listing-bank-header',wrong_header,'listing source header','rebound'),
      ('wrong-listing-origin-header',wrong_origin,'listing source header','rebound'),
      ('extra-listing-file-header',lambda p:(p/'a/bank1.lst').open('ab').write(b'\n------- FILE forged\n'),'extra listing header','rebound'),
      ('wrong-tool-rebound',wrong_tool,'qualified tool profile','rebound'),
      ('wrong-tool-binary',lambda p:mutate(p/'tool-evidence/python',530),'unqualified tool binary','rebound'),
      ('wrong-profile',lambda p:rewrite(p,'tools.json','profile','other-profile'),'qualified tool profile','rebound'),
      ('wrong-argv',wrong_argv,'process records','rebound'),
      ('wrong-cwd',wrong_cwd,'process records','rebound'),
      ('faked-log',lambda p:(p/'a/bank3.log').write_text('Complete without native log\n'),'native transcript','rebound'),
      ('incomplete-pair',lambda p:shutil.rmtree(p/'b'),'No such file or directory','rebound'),
      ('unexpected-extra-artifact',lambda p:(p/'extra').write_text('unexpected'),'inventory','rebound'),
      ('wrong-scope-variant-receipt',lambda p:rewrite(p,'receipt.json','variant','I_MINT_LANE'),'receipt','rebound'),
      ('duplicate-manifest-key',lambda p:(p/'manifest.json').write_text('{"same":0,"same":1}'),'duplicate JSON key','strict'),
      ('link-instead-of-artifact',lambda p:(p/'extra-link').symlink_to('receipt.json'),'nonregular item','transport'),
    ]
    with TemporaryDirectory(prefix='hud-bq-negative-',dir=opt.report.parent) as tmp:
        tmp=Path(tmp)
        for label,change,expect,mode in tests:
            p=tmp/label
            shutil.copytree(opt.delivery,p)
            change(p)
            if mode=='rebound':reseal(p)
            if mode=='transport':write(p/'manifest.json',inventory(p))
            invoke(label,cmd+[p],expect,mode)
            shutil.rmtree(p)
        lane_bad=tmp/'upstream-bad'
        shutil.copytree(opt.upstream,lane_bad)
        mutate(lane_bad/'source.zip',2)
        invoke('wrong-pinned-upstream',[sys.executable,WRAPPER,'verify',lane_bad,opt.lane,opt.delivery],'REJECTED:','provenance')
        lane_bad=tmp/'lane-bad'
        shutil.copytree(opt.lane,lane_bad)
        mutate(lane_bad/'a/bank0.asm',10)
        invoke('wrong-pinned-lane',[sys.executable,WRAPPER,'verify',opt.upstream,lane_bad,opt.delivery],'REJECTED:','provenance')
        def reject_live(label,executable,dasm,out,expect):
            ok=invoke(label,executable+[WRAPPER,'build',opt.upstream,opt.lane,dasm,out],expect,'live-build')
            results[-1]['no_publication']=not out.exists()
            results[-1]['passed']=ok and not out.exists()
        reject_live('wrong-live-python',[sys.executable],opt.dasm,tmp/'never-wrong-python','qualified Python version')
        bad_dasm=tmp/'bad-dasm';shutil.copy2(opt.dasm,bad_dasm);mutate(bad_dasm,128)
        reject_live('wrong-live-dasm',[opt.qualified_launcher,'/opt/pyvenv/bin/python'],bad_dasm,tmp/'never-wrong-dasm','wrong DASM binary')
        invoke('no-overwrite',[opt.qualified_launcher,'/opt/pyvenv/bin/python',WRAPPER,'build',opt.upstream,opt.lane,opt.dasm,opt.delivery],'existing/stale output','live-build')
    assert inventory(opt.delivery)==oid
    invoke('positive-original-remains',cmd+[opt.delivery],'HUD_FAST_RAM2_BCD_NATIVE_GATE_PASS','positive')
    counts={mode:sum(r['mode']==mode for r in results) for mode in sorted({r['mode'] for r in results})}
    result=dict(total=len(results),passed=sum(r['passed'] for r in results),counts=counts,details=results)
    write(opt.report,result)
    print(json.dumps({k:v for k,v in result.items() if k!='details'}),flush=True)
    return 0 if all(r['passed'] for r in results) else 4
if __name__=='__main__':sys.exit(main())
