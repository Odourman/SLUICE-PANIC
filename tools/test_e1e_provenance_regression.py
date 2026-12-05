#!/usr/bin/env python3
"""Repeat independent 56-case regression population, plus strict-evidence cases.
Based on VERIFICATION II's archived lab; only disposable copies. Not independent acceptance.
"""
import sys, os, shutil, tempfile, subprocess, json, zipfile, stat, hashlib, concurrent.futures, signal, time, argparse
from pathlib import Path
import build_e1e_provenance as h
parser=argparse.ArgumentParser(description=__doc__)
for name in ['valid','dzip','ezip','dasm','report']: parser.add_argument('--'+name,type=Path,required=True)
parser.add_argument('--ci-context',type=Path)
a=parser.parse_args(); D,E,tool,base=(getattr(a,k).resolve() for k in ('dzip','ezip','dasm','valid')); wrapper=Path(h.__file__).resolve()
context=h.load(a.ci_context) if a.ci_context else None
EXTRA=['--ci-context',str(a.ci_context.resolve())] if a.ci_context else []
h.verify(base,context)
results=[]
def record(name,expected,actual,reason):
 r=dict(case=name,expected=expected,actual=actual,reason=reason);results.append(r);print(json.dumps(r),flush=True)
def manifest(root):
 # Independent inventory; no HEALTH helper used except exact MAIN reproduction.
 files={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file() and p!=root/'manifest.json'}
 (root/'manifest.json').write_text(json.dumps(files,sort_keys=True))
def delivery(name,mutate,expected='REJECT',rehash=True,health_inventory=False):
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)/'delivery';shutil.copytree(base,p);mutate(p)
  if rehash:
   if health_inventory:(p/'manifest.json').write_text(json.dumps(h.inventory(p)))
   else:manifest(p)
  out=subprocess.run([sys.executable,'-I',str(wrapper),'verify',str(p),*EXTRA],capture_output=True,text=True)
  record(name,expected,'ACCEPT' if out.returncode==0 else 'REJECT',(out.stdout+out.stderr).strip()[-1000:])
def receipt_change(fn):
 def m(p):
  q=p/'receipt.json';j=json.loads(q.read_text());fn(j);q.write_text(json.dumps(j))
 return m
fields=['python','git','source_zip_sha256','generator_inputs_sha256','commands','infrastructure_commit_ci','ci_run_id']
delivery('MAIN-BUILD-001',receipt_change(lambda j:[j.pop(k) for k in fields]),health_inventory=True)
for k in fields:
 delivery('missing_'+k,receipt_change(lambda j,k=k:j.pop(k)))
for k,v in {'python':[], 'git':'', 'source_zip_sha256':['0'*64,'0'*64], 'generator_inputs_sha256':{'D':{'src/main.asm':'0'*64},'E':{}},'commands':[], 'infrastructure_commit_ci':'not-a-commit','ci_run_id':-12, 'dasm_version':'wrong', 'result':'build failed'}.items():
 delivery('invalid_'+k,receipt_change(lambda j,k=k,v=v:j.__setitem__(k,v)))
delivery('ci_local_contradiction',receipt_change(lambda j:j.update(infrastructure_commit_ci=None,ci_run_id='123456')))
delivery('receipt_optimize_false',receipt_change(lambda j:j.update(optimize=False)))
delivery('receipt_optimize_float',receipt_change(lambda j:j.update(optimize=0.0)))
delivery('pinned_rom_claim_wrong',receipt_change(lambda j:j['rom'].update(E='0'*64)))
delivery('pinned_dasm_claim_wrong',receipt_change(lambda j:j.update(dasm_sha256='0'*64)))
delivery('corrupt_receipt_without_remanifest',receipt_change(lambda j:j.update(python='')),rehash=False)
delivery('corrupt_diff_json_rehashed',lambda p:(p/'E/diff.json').write_text('{"wrong":true}'))
delivery('corrupt_bank_report_rehashed',lambda p:(p/'D/bank_report.json').write_text('not json'))
delivery('empty_build_logs_rehashed',lambda p:(p/'D-build.log').write_text(''))
delivery('empty_extra_directory',lambda p:(p/'unexpected-empty').mkdir(),expected='ACCEPT')
# File identity checks: rehash separately so manifest cannot mask later check.
def flip(p):
 b=bytearray(p.read_bytes());b[0]^=1;p.write_bytes(b)
for rel in ['E/FISH_SLUICE_RC5_E1E_NTSC.bin','E/NTSC_bank2.bin','E/bank1.asm','E/NTSC_bank2.sym','E/NTSC_bank1.lst','E/NTSC.sym','E/SLUICE_PANIC_NTSC.bin']:
 delivery('flip_'+rel,lambda p,r=rel:flip(p/r))
def swap(p):
 x=p/'E/NTSC_bank1.bin';y=p/'E/NTSC_bank2.bin';a=x.read_bytes();x.write_bytes(y.read_bytes());y.write_bytes(a)
delivery('swapped_bank_files',swap)
delivery('missing_bank',lambda p:(p/'E/NTSC_bank2.bin').unlink())
delivery('extra_payload',lambda p:(p/'unexpected').write_text('x'))
delivery('manifest_missing_entry',lambda p:(p/'manifest.json').write_text('{}'),rehash=False)
# Actual CLI; compare output existence, messages; special symlink behavior.
def build_case(name,root,d=D,e=E,t=tool,flags=(),extra=None,existing=None,expected='REJECT'):
 out=root/name
 if existing=='dangling':out.symlink_to(root/'nonexistent-target')
 elif existing=='dir':out.mkdir();(out/'sentinel').write_text('preserve')
 env=dict(os.environ);env.pop('PYTHONOPTIMIZE',None);env.update(extra or {})
 r=subprocess.run([sys.executable,*flags,str(wrapper),'build','--dzip',str(d),'--ezip',str(e),'--dasm',str(t),'--output',str(out),*EXTRA],env=env,capture_output=True,text=True,timeout=60)
 record(name,expected,'ACCEPT' if r.returncode==0 else 'REJECT',(r.stdout+r.stderr).strip()[-800:]+f'; output_lexists={os.path.lexists(out)}; dangling_preserved={out.is_symlink()}; sentinel_preserved={(out/"sentinel").is_file()}')
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)
 for name,flags,extra in [('O',['-O'],None),('OO',['-OO'],None),('env_opt',[],{'PYTHONOPTIMIZE':'1'}),('isolated_env_opt',['-I'],{'PYTHONOPTIMIZE':'2'})]:build_case(name,root,flags=flags,extra=extra)
 build_case('existing_output',root,existing='dir');build_case('dangling_output',root,existing='dangling')
 build_case('wrong_version',root,d=E)
 (root/'bad.zip').write_bytes(b'badzip');build_case('bad_zip',root,d=root/'bad.zip')
 def altered_zip(name,mode):
  f=root/(name+'.zip')
  with zipfile.ZipFile(D) as z,zipfile.ZipFile(f,'w') as w:
   for i in z.infolist():
    data=z.read(i)
    if i.filename=='src/main.asm' and mode=='content':data+=b'\n;corrupt\n'
    if i.filename=='src/main.asm' and mode=='mode':i.external_attr=(0o100755<<16)
    w.writestr(i,data)
   if mode=='path':w.writestr('../escaped','x')
   if mode=='dup':w.writestr('src/main.asm',z.read('src/main.asm'))
   if mode=='symlink':
    i=zipfile.ZipInfo('link');i.create_system=3;i.external_attr=0o120777<<16;w.writestr(i,'/tmp/nowhere')
  return f
 for name,mode in [('source_bytes','content'),('source_exec_mode','mode'),('source_path_traversal','path'),('source_duplicate','dup'),('source_symlink','symlink')]:build_case(name,root,d=altered_zip(name,mode))
 bad=root/'fake-dasm';shutil.copy2(tool,bad);flip(bad);build_case('wrong_dasm_binary',root,t=bad)
 # Two actual simultaneous full builds with identical destination (not only publish()).
 out=root/'race';cmd=[sys.executable,'-I',str(wrapper),'build','--dzip',str(D),'--ezip',str(E),'--dasm',str(tool),'--output',str(out),*EXTRA]
 ps=[subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
 rr=[(p.communicate(timeout=60),p.returncode) for p in ps];valid=out.is_dir() and subprocess.run([sys.executable,'-I',str(wrapper),'verify',str(out),*EXTRA],capture_output=True).returncode==0
 record('full_build_race','ONE_ACCEPT','ONE_ACCEPT' if sum(x[1]==0 for x in rr)==1 and valid else 'FAIL',repr(rr)[-1200:])
 # Verify root symlink separately; valid payload is not corrupted, root policy is not explicit.
 link=root/'delivery-link';link.symlink_to(base,target_is_directory=True);r=subprocess.run([sys.executable,'-I',str(wrapper),'verify',str(link),*EXTRA],capture_output=True,text=True);record('verify_root_symlink','REJECT','ACCEPT' if r.returncode==0 else 'REJECT',r.stdout+r.stderr)
 # Internal symlink should reject even if targets identical.
 p=root/'inside';shutil.copytree(base,p);f=p/'D-build.log';f.unlink();f.symlink_to(base/'D-build.log');r=subprocess.run([sys.executable,'-I',str(wrapper),'verify',str(p),*EXTRA],capture_output=True,text=True);record('verify_payload_symlink','REJECT','ACCEPT' if r.returncode==0 else 'REJECT',r.stdout+r.stderr)
 # SIGKILL actual full build while staging is present. 
 out=root/'killed';cmd[cmd.index('--output')+1]=str(out);p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
 end=time.monotonic()+5
 while not list(root.glob('.e1e-unvalidated-*')) and p.poll() is None and time.monotonic()<end:time.sleep(.001)
 if p.poll() is None:os.killpg(p.pid,signal.SIGKILL)
 p.communicate(timeout=10);record('actual_kill','NO_PUBLISH','NO_PUBLISH' if p.returncode==-9 and not out.exists() else 'FAIL',f'rc={p.returncode}, output={out.exists()}, private_staging={len(list(root.glob(".e1e-unvalidated-*")))}')
# Additional semantic evidence and typed metadata controls; all remanifested.
delivery('extra_receipt_key',receipt_change(lambda j:j.update(extra='not allowed')))
delivery('duplicate_receipt_key',lambda p:(p/'receipt.json').write_text((p/'receipt.json').read_text().replace('"optimize": 0','"optimize": 0, "optimize": 0')))
delivery('wrong_schema',receipt_change(lambda j:j.update(schema='old')))
delivery('wrong_ci_attempt',receipt_change(lambda j:j.update(ci_run_attempt='999')))
delivery('combined_MAIN',lambda p:(receipt_change(lambda j:j.pop('source_zip_sha256'))(p),(p/'D/bank_report.json').write_text('bad'),(p/'E/diff.json').write_text('{}'),(p/'D-build.log').write_text('')))
def json_change(rel,fn):
 def m(p):
  q=p/rel;j=json.loads(q.read_text());fn(j);q.write_text(json.dumps(j))
 return m
delivery('diff_count_wrong',json_change('E/diff.json',lambda j:j['banks'][1].update(changed=83)))
delivery('diff_removed_symbol_wrong',json_change('E/diff.json',lambda j:j['banks'][1]['removed_symbols'].update(digits=0)))
delivery('diff_bool_count',json_change('E/diff.json',lambda j:j['banks'][0].update(changed=False)))
delivery('bank_end_wrong',json_change('D/bank_report.json',lambda j:j['NTSC']['banks'][1].update(end='0xff09')))
delivery('bank_order_wrong',json_change('D/bank_report.json',lambda j:j['NTSC']['banks'].reverse()))
delivery('truncated_log',lambda p:(p/'E-build.log').write_text((p/'E-build.log').read_text()[:-25]))
def process_change(fn):
 def m(p):
  json_change('processes.json',fn)(p);receipt_change(lambda j:j.update(processes_sha256=h.digest(p/'processes.json')))(p)
 return m
delivery('process_exit_wrong',process_change(lambda j:j['builds']['D'].update(returncode=1)))
delivery('process_argv_wrong',process_change(lambda j:j['builds']['D'].update(argv=['false'])))
delivery('process_bool_exit',process_change(lambda j:j['builds']['E'].update(returncode=False)))
delivery('process_outputs_wrong',process_change(lambda j:j['builds']['D']['outputs'].clear()))
delivery('source_archive_wrong',lambda p:(p/'source-D.zip').write_bytes((p/'source-E.zip').read_bytes()))
def source_tree_wrong(p):
 (p/'source-D.zip').write_bytes((p/'source-E.zip').read_bytes());receipt_change(lambda j:j['source_zip_sha256'].__setitem__(0,h.digest(p/'source-D.zip')))(p)
delivery('source_tree_wrong_rehashed',source_tree_wrong)
delivery('probe_version_wrong',lambda p:(p/'git-version.log').write_text('git version 0.0.0'))
delivery('probe_dasm_empty',lambda p:(p/'dasm-version.log').write_text(''))
# Actual publish path for corrected MAIN witness.
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'stage';out=Path(t)/'published';shutil.copytree(base,p);receipt_change(lambda j:[j.pop(k) for k in fields])(p);manifest(p)
 try: h.publish(p,out,context)
 except (h.GateError,OSError,ValueError) as exc: record('MAIN_publish','REJECT','REJECT' if not out.exists() else 'FAIL',str(exc))
 else: record('MAIN_publish','REJECT','ACCEPT','unexpected publish')
# ZIP packaging differences preserve canonical Git tree, but archive hash must match retained bytes.
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'delivery';shutil.copytree(base,p);q=p/'source-D.zip';new=p/'repacked.zip'
 with zipfile.ZipFile(q) as z,zipfile.ZipFile(new,'w',compression=zipfile.ZIP_STORED) as w:
  for i in z.infolist(): w.writestr(i,z.read(i))
 new.replace(q);receipt_change(lambda j:j['source_zip_sha256'].__setitem__(0,h.digest(q)))(p);manifest(p)
 try: h.verify(p,context);record('same_tree_repack','ACCEPT','ACCEPT','archive identity updated; canonical tree unchanged')
 except Exception as exc: record('same_tree_repack','ACCEPT','REJECT',str(exc))
# Trusted CI context must be separate, never read from receipt.
if context:
 wrong={**context,'run_attempt':str(int(context['run_attempt'])+1)}
 try:h.verify(base,wrong)
 except h.GateError as exc:record('trusted_ci_mismatch','REJECT','REJECT',str(exc))
 else:record('trusted_ci_mismatch','REJECT','ACCEPT','unexpected')
else:
 wrong=dict(repository=h.REPO,workflow=h.WORKFLOW,head_sha='a'*40,run_id='1',run_attempt='1')
 try:h.verify(base,wrong)
 except h.GateError as exc:record('trusted_ci_mismatch','REJECT','REJECT',str(exc))
 else:record('trusted_ci_mismatch','REJECT','ACCEPT','unexpected')
h.verify(base,context);record('valid_positive','ACCEPT','ACCEPT','actual strict verifier')
a.report.write_text(json.dumps(results,indent=2)+'\n')
unexpected=[r['case'] for r in results if r['actual']!=r['expected']]
print('TOTAL',len(results),'unexpected',unexpected)
if unexpected:sys.exit(1)
