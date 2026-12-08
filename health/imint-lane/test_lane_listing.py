#!/usr/bin/env python3
"""Local disposable regression suite; uses actual CLI, never publishes mutated evidence.
Usage: python test_lane_listing.py WORKSPACE. Expected workspace layout in REPRODUCE.md.
"""
import hashlib,json,os,pathlib,re,shutil,subprocess,sys,tempfile
R=pathlib.Path(sys.argv[1]).resolve(); sys.path.insert(0,str(R/'repo/tools'))
import build_imint as v3
import build_imint_lane as lane
WRAPPER=R/'repo/tools/build_imint_lane.py'; C=R/'candidate'; U=R/'upstream'
DASM=R/'kitzip/kit/bin/dasm'; PATCH=R/'health/implementation/health/imint-lane/source.diff'
cmd=[sys.executable,'-I',str(WRAPPER)];rows=[]
def check(x,msg):
 if not x:raise RuntimeError(msg)
def run(label,args,ok=False,env=None,reason=None):
 q=subprocess.run(cmd+list(map(str,args)),capture_output=True,text=True,env=env,timeout=60)
 passed=(q.returncode==0)==ok and (reason is None or reason in q.stderr) and ('IMINT_LANE_NATIVE_GATE_PASS' in q.stdout)==ok
 row=dict(label=label,expected_accept=ok,exit=q.returncode,stdout=q.stdout,stderr=q.stderr,passed=passed)
 rows.append(row);print(json.dumps(row),flush=True);return q

def rebind(d):
 # Recompute raw output evidence, process digest, wrapper identity and manifest;
 # intentionally leave independently pinned semantic identity unchanged.
 rr=v3.strict(d/'processes.json')
 for r in rr:
  for name in r['outputs']:r['outputs'][name]=v3.digest(d/r['pair']/name)
 v3.write(d/'processes.json',rr);rc=v3.strict(d/'receipt.json');rc['wrapper_sha256']=v3.digest(WRAPPER);rc['processes_sha256']=v3.digest(d/'processes.json');v3.write(d/'receipt.json',rc)
 v3.write(d/'manifest.json',v3.inventory(d))

def replace_once(raw,old,new):
 check(raw.count(old)==1,repr(old));return raw.replace(old,new,1)
def line_edit(raw,old,new):
 lines=raw.splitlines(keepends=True);idx=[i for i,l in enumerate(lines) if b'f431' in l and b'ldx' in l];check(len(idx)==1,'opcode row');lines[idx[0]]=replace_once(lines[idx[0]],old,new);return b''.join(lines)
def head_edit(raw,fn):
 h,sep,b=raw.partition(b'\n');return fn(h)+sep+b

def change(d,n,i,fn):
 p=d/n/f'NTSC_bank{i}.lst';raw=p.read_bytes();new=fn(raw);check(raw!=new,'mutation must change bytes');p.write_bytes(new)

with tempfile.TemporaryDirectory(prefix='lane-listing-test-',dir=R) as t:
 t=pathlib.Path(t)
 run('fresh_double_positive',['verify',C,U],True)
 # Archived genuine and exact original coordinated witnesses, now rebind only
 # corrected wrapper identity and existing data checks on disposable copies.
 for name,src in [('archived_genuine',R/'ref/candidate'),('original_unoptimized_listing',R/'witnesses/bank1_listing_from_unoptimized_mint'),('original_failed_listing',R/'witnesses/bank1_listing_semantically_failed')]:
  d=t/name;shutil.copytree(src,d);rebind(d);run(name,['verify',d,R/'ref/upstream'],name=='archived_genuine');shutil.rmtree(d)
 # Both-pair mutations are identical after normalization unless testing wrong
 # path or pair; rebind all candidate output records and receipt/manifest.
 cases=[('opcode',lambda raw:line_edit(raw,b'a6 a8',b'a5 a8')),('instruction_address',lambda raw:line_edit(raw,b'f431',b'f430')),('source_row',lambda raw:line_edit(raw,b'ldx\tlane',b'lda\tlane')),('empty',lambda raw:b''),('truncated',lambda raw:raw[:len(raw)//2]),('mixed_rows',lambda raw:raw+b'Assembly FAILED: no instructions emitted.\n'),('wrong_bank',lambda raw:head_edit(raw,lambda h:h.replace(b'/bank1.asm',b'/bank0.asm'))),('wrong_path',lambda raw:head_edit(raw,lambda h:h.replace(b'/stage/',b'/other/'))),('wrong_header',lambda raw:head_edit(raw,lambda h:h.replace(b'PASS 2',b'PASS 1'))),('extra_file_header',lambda raw:raw+raw.splitlines(keepends=True)[0]),('single_pair_opcode',lambda raw:line_edit(raw,b'a6 a8',b'a5 a8'))]
 for name,mut in cases:
  d=t/name;shutil.copytree(C,d)
  for n in ('a',) if name=='single_pair_opcode' else ('a','b'):change(d,n,1,mut)
  rebind(d);run(name,['verify',d,U]);shutil.rmtree(d)
 d=t/'wrong_pair';shutil.copytree(C,d);a=(d/'a/NTSC_bank1.lst').read_bytes();(d/'b/NTSC_bank1.lst').write_bytes(a);rebind(d);run('wrong_pair',['verify',d,U],reason='listing actual source location');shutil.rmtree(d)
 for i in (0,2,3):
  for mode in ('content','path'):
   name=f'bank{i}_{mode}';d=t/name;shutil.copytree(C,d)
   for n in ('a','b'):change(d,n,i,(lambda raw:raw+b'; inconsistent\n') if mode=='content' else (lambda raw:head_edit(raw,lambda h:h.replace(b'/stage/',b'/other/'))))
   rebind(d);run(name,['verify',d,U]);shutil.rmtree(d)
 # Preserve all nine original candidate checks, on genuine corrected delivery.
 for name,rel,mut in [('altered_candidate','a/I_MINT_LANE_NTSC.bin',lambda x:x[:200]+bytes([x[200]^1])+x[201:]),('altered_bank','a/NTSC_bank1.bin',lambda x:x[:300]+bytes([x[300]^1])+x[301:]),('altered_source','a/bank1.asm',lambda x:x+b'; unapproved extra\n'),('wrong_patch','source.diff',lambda x:x+b'\n'),('failed_transcript','a/NTSC_bank1.log',lambda x:b'Complete. (1)\n'),('manifest_missing','manifest.json',lambda x:b'{}')]:
  d=t/name;shutil.copytree(C,d);f=d/rel;f.write_bytes(mut(f.read_bytes()))
  if name!='manifest_missing':v3.write(d/'manifest.json',v3.inventory(d))
  run(name,['verify',d,U]);shutil.rmtree(d)
 p=t/'wrong.diff';p.write_bytes(PATCH.read_bytes()+b'\n');o=t/'no_output';run('wrong_patch_before_build',['build',U,DASM,p,o]);check(not o.exists(),'invalid output exists')
 o=t/'existing';o.mkdir();(o/'preserve').write_text('must survive');run('stale_output',['build',U,DASM,PATCH,o]);check((o/'preserve').read_text()=='must survive','overwrite')
 run('optimized_env',['verify',C,U],env=dict(os.environ,PYTHONOPTIMIZE='1'))
 # Actual build CLI main via runpy, with a test-only subprocess hook corrupting
 # the freshly assembled listing after the real native assembler has returned.
 # No production seam, no fake assembler, no mutation to the ROM or tool.
 driver=t/'inject.py';driver.write_text('''import runpy,subprocess,sys,pathlib\nreal=subprocess.run\ndef inject(*args,**kw):\n q=real(*args,**kw)\n argv=args[0] if args else kw.get('args',[])\n if q.returncode==0 and isinstance(argv,list):\n  for arg in argv:\n   if isinstance(arg,str) and arg.startswith('-l') and arg.endswith('/stage/a/NTSC_bank1.lst'):\n    pathlib.Path(arg[2:]).write_bytes(b'Assembly FAILED: no instructions emitted.\\n');print('TEST_ONLY_POST_NATIVE_LISTING_INJECTION',file=sys.stderr)\n return q\nsubprocess.run=inject\nscript=sys.argv[1];sys.argv=sys.argv[1:];runpy.run_path(script,run_name='__main__')\n''')
 o=t/'injected_no_publish';q=subprocess.run([sys.executable,'-I',str(driver),str(WRAPPER),'build',str(U),str(DASM),str(PATCH),str(o)],capture_output=True,text=True,timeout=60)
 passed=q.returncode!=0 and not os.path.lexists(o) and 'TEST_ONLY_POST_NATIVE_LISTING_INJECTION' in q.stderr and 'listing header missing' in q.stderr
 rows.append(dict(label='post_native_listing_injection_no_publication',expected_accept=False,exit=q.returncode,stdout=q.stdout,stderr=q.stderr,output_exists=os.path.lexists(o),passed=passed));print(json.dumps(rows[-1]),flush=True)
(R/'logs/listing_regression.json').write_text(json.dumps(rows,indent=2)+'\n');check(all(r['passed'] for r in rows),'regression failure')
