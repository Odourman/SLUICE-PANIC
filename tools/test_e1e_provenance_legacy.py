#!/usr/bin/env python3
"""Negative controls for hardened wrapper, not modified product candidates.
Use a fresh validated delivery and pinned source archives. No test hooks in CLI.
"""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch
import zipfile
import build_e1e_provenance as h


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def flip(path, index=0):
    b = bytearray(path.read_bytes()); b[index] ^= 1; path.write_bytes(b)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['valid', 'dzip', 'ezip', 'dasm']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--ci-context',type=Path)
    a = p.parse_args()
    context=h.load(a.ci_context) if a.ci_context else None
    extra=['--ci-context',str(a.ci_context.resolve())] if a.ci_context else []
    h.interpreter()
    valid, dzip, ezip, dasm = (getattr(a, k).resolve() for k in ['valid','dzip','ezip','dasm'])
    h.verify(valid,context)
    records = []
    with tempfile.TemporaryDirectory(prefix='health-negative-') as tmp:
        root = Path(tmp)
        def record(name, reason):
            records.append({'case': name, 'status': 'PASS_REJECTED', 'reason': str(reason)[:300]})
            print('PASS_REJECTED', name, str(reason)[:140], flush=True)
        def cli(name, flags=(), env_extra=None, d=dzip, e=ezip, tool=dasm, existing=False):
            out = root / name
            if existing:
                out.mkdir(); (out/'sentinel').write_text('preserve')
            cmd = [sys.executable,*flags,str(Path(h.__file__).resolve()),'build','--dzip',str(d),'--ezip',str(e),'--dasm',str(tool),'--output',str(out),*extra]
            env = dict(os.environ); env.pop('PYTHONOPTIMIZE',None); env.update(env_extra or {})
            r = subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=60)
            need(r.returncode != 0 and 'REJECTED:' in r.stderr,name+' did not fail cleanly')
            need((not out.exists()) if not existing else list(out.iterdir())==[out/'sentinel'] and (out/'sentinel').read_text()=='preserve',name+' published/overwrote output')
            record(name,r.stderr.strip())
        cli('python_O',('-O',)); cli('python_OO',('-OO',)); cli('python_optimize_env',env_extra={'PYTHONOPTIMIZE':'1'})
        cli('existing_output',existing=True)
        badzip=root/'bad-source.zip'
        with zipfile.ZipFile(dzip) as src,zipfile.ZipFile(badzip,'w') as dst:
            for i in src.infolist():
                b=src.read(i)
                dst.writestr(i,b+b'\n; diagnostic corruption\n' if i.filename=='src/main.asm' else b)
        cli('wrong_source_tree',d=badzip)
        badtool=root/'bad-dasm';shutil.copy2(dasm,badtool);flip(badtool)
        cli('wrong_tool_identity',tool=badtool)
        cli('wrong_source_version',d=ezip)
        def reject_delivery(name, mutate):
            stage=root/(name+'-stage'); out=root/(name+'-out')
            shutil.copytree(valid,stage); mutate(stage)
            try:
                h.publish(stage,out,context)
            except (h.GateError,OSError,ValueError,KeyError) as exc:
                need(not out.exists(),name+' published invalid data'); record(name,exc)
            else:
                raise RuntimeError(name+' was published')
        def bank(s,i=0,v='E'): return s/v/f'NTSC_bank{i}.bin'
        def rom(s,v='E'): return s/v/h.NAMES[v]
        def swap(s):
            x,y=bank(s,1),bank(s,2); a,b=x.read_bytes(),y.read_bytes();x.write_bytes(b);y.write_bytes(a)
        def order(s):
            b=rom(s).read_bytes();rom(s).write_bytes(b[4096:8192]+b[:4096]+b[8192:])
        def wrong_hash(s):
            q=s/'receipt.json';j=json.loads(q.read_text());j['rom']['E']='0'*64;q.write_text(json.dumps(j))
        def outside(s):
            flip(bank(s),100);b=bytearray(rom(s).read_bytes());b[100]^=1;rom(s).write_bytes(b);(s/'E'/'SLUICE_PANIC_NTSC.bin').write_bytes(b)
        def wrong_baseline(s):
            rom(s,'D').write_bytes(rom(s).read_bytes())
        def wrong_manifest(s):
            q=s/'manifest.json';j=json.loads(q.read_text());j.pop(next(iter(j)));q.write_text(json.dumps(j))
        reject_delivery('missing_bank',lambda s:bank(s).unlink())
        reject_delivery('truncated_bank',lambda s:bank(s).write_bytes(bank(s).read_bytes()[:100]))
        reject_delivery('oversized_bank',lambda s:bank(s).write_bytes(bank(s).read_bytes()+b'\0'))
        reject_delivery('swapped_banks',swap)
        reject_delivery('wrong_bank_order_in_rom',order)
        reject_delivery('one_rom_byte',lambda s:flip(rom(s)))
        reject_delivery('wrong_expected_hash_receipt',wrong_hash)
        reject_delivery('wrong_baseline',wrong_baseline)
        reject_delivery('outside_allowed_diff',outside)
        reject_delivery('wrong_vector',lambda s:flip(bank(s),4095))
        reject_delivery('missing_generated_asm',lambda s:(s/'E'/'bank2.asm').unlink())
        reject_delivery('corrupt_symbol',lambda s:flip(s/'E'/'NTSC_bank2.sym'))
        reject_delivery('corrupt_listing',lambda s:flip(s/'E'/'NTSC_bank2.lst',100))
        reject_delivery('manifest_missing_entry',wrong_manifest)
        reject_delivery('corrupt_manifest_bound_log',lambda s:flip(s/'D-build.log'))
        reject_delivery('extra_unlisted_payload',lambda s:(s/'extra').write_text('unexpected'))
        # Exercise the actual subprocess status gate, with a diagnostic-only test seam.
        original=h.run
        for name in ['failed_generator','failed_native_dasm','partial_successful_generator']:
            out=root/name
            def injected(cmd,cwd,env,log=None):
                if 'tools/build_rc5_e1d.py' in cmd:
                    dest=Path(cmd[-1]);dest.mkdir();(dest/'NTSC_bank0.bin').write_bytes(b'partial')
                    if name=='failed_generator':
                        return original([sys.executable,'-c','import sys; sys.exit(7)'],cwd,env,log)
                    if name=='failed_native_dasm':
                        bad=cwd/'diagnostic_invalid.asm';bad.write_text('    processor 6502\n    ERR\n')
                        return original(['dasm',str(bad),'-f3','-o'+str(dest/'bad.bin')],cwd,env,log)
                    return 'injected success without required outputs'
                return original(cmd,cwd,env,log)
            try:
                with patch.object(h,'run',side_effect=injected): h.build(dzip,ezip,dasm,out,context)
            except (h.GateError,OSError) as exc:
                need(not out.exists(),name+' published');record(name,exc)
            else: raise RuntimeError(name+' not rejected')
        # Kill a real fresh build process group after staging has begun.
        out=root/'interrupted_output'
        cmd=[sys.executable,str(Path(h.__file__).resolve()),'build','--dzip',str(dzip),'--ezip',str(ezip),'--dasm',str(dasm),'--output',str(out),*extra]
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        before=set(root.glob('.e1e-unvalidated-*'))
        deadline=time.monotonic()+10
        try:
            while not (set(root.glob('.e1e-unvalidated-*'))-before) and proc.poll() is None and time.monotonic()<deadline: time.sleep(.001)
            need(proc.poll() is None and (set(root.glob('.e1e-unvalidated-*'))-before),'could not witness active staging')
            os.killpg(proc.pid,signal.SIGKILL);proc.communicate(timeout=10)
            need(proc.returncode<0 and not out.exists(),'interrupted build published');record('interrupted_actual_build',f'signal {-proc.returncode}; no output')
        finally:
            if proc.poll() is None: os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        # Atomic collision: both stages validated; exactly one may become final.
        stages=[root/'race_a',root/'race_b'];out=root/'race_out'
        for stage in stages: shutil.copytree(valid,stage)
        def contender(stage):
            try: h.publish(stage,out,context);return True
            except (h.GateError,OSError): return False
        with concurrent.futures.ThreadPoolExecutor(2) as pool: outcomes=list(pool.map(contender,stages))
        need(sum(outcomes)==1,'atomic concurrent collision did not reject exactly one');h.verify(out,context);record('concurrent_publish_collision',outcomes)
    print(json.dumps({'negative_controls':len(records),'results':records},indent=2))
    return 0

if __name__=='__main__': sys.exit(main())
