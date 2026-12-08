#!/usr/bin/env python3
"""Bounded local negative controls; no modified ROM is published."""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys, tempfile
P=Path.cwd();sys.path.insert(0,str(P/'src/tools'))
import build_imint_lane as lane
import build_imint as v3
results=[]
with tempfile.TemporaryDirectory(prefix='lane-negative-',dir=P) as t:
 t=Path(t)
 cmd=[sys.executable,'-I',str(P/'src/tools/build_imint_lane.py')]
 def run(label,args,ok=False,env=None):
  p=subprocess.run(cmd+args,capture_output=True,text=True,env=env);results.append({'name':label,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'expected_accept':ok,'pass':(p.returncode==0)==ok});return p.returncode
 run('valid_reference',['verify',str(P/'candidate'),str(P/'upstream')],True)
 for label,rel,mut in [('altered_candidate','a/I_MINT_LANE_NTSC.bin',lambda x:x[:200]+bytes([x[200]^1])+x[201:]),('altered_bank','a/NTSC_bank1.bin',lambda x:x[:300]+bytes([x[300]^1])+x[301:]),('altered_source','a/bank1.asm',lambda x:x+b'; unapproved extra\n'),('wrong_patch','source.diff',lambda x:x+b'\n'),('failed_transcript','a/NTSC_bank1.log',lambda x:b'Complete. (1)\n'),('manifest_missing','manifest.json',lambda x:b'{}')]:
  d=t/label;shutil.copytree(P/'candidate',d);f=d/rel;f.write_bytes(mut(f.read_bytes()));
  if label!='manifest_missing':v3.write(d/'manifest.json',v3.inventory(d))
  run(label,['verify',str(d),str(P/'upstream')]);shutil.rmtree(d)
 # Deliberately wrong patch must reject before any build and never create output.
 p=t/'wrong.diff';p.write_bytes((P/'implementation/health/imint-lane/source.diff').read_bytes()+b'\n');o=t/'no_output'
 run('wrong_patch_before_build',['build',str(P/'upstream'),str(P/'kitwrap/kit/bin/dasm'),str(p),str(o)])
 if o.exists():raise RuntimeError('invalid output exists')
 p=t/'existing';p.mkdir();(p/'preserve').write_text('must survive')
 run('stale_output',['build',str(P/'upstream'),str(P/'kitwrap/kit/bin/dasm'),str(P/'implementation/health/imint-lane/source.diff'),str(p)])
 if (p/'preserve').read_text()!='must survive':raise RuntimeError('overwrite')
 import os
 e=dict(os.environ,PYTHONOPTIMIZE='1');run('optimized_env',['verify',str(P/'candidate'),str(P/'upstream')],env=e)
 # -I ignores PYTHONOPTIMIZE, but host() explicitly checks the environment too.
(Path('evidence/native_negative.json')).write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2));
if not all(x['pass'] for x in results):sys.exit(1)
