"""Rebuild the experimental candidate in a fresh directory from exact archived E1E source.
Usage: python reproduce_flow.py --dasm /path/to/approved/dasm --out new-empty-dir
The supplied exact_E1E_source.zip and build_flow_opt.py must be beside this script.
"""
from pathlib import Path
import argparse,subprocess,hashlib,zipfile,os,shutil,sys
if not __debug__ or sys.flags.optimize or os.environ.get("PYTHONOPTIMIZE"):
    raise SystemExit("Run without Python optimization")
p=argparse.ArgumentParser();p.add_argument('--dasm',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();src=Path(__file__).resolve().parent;out=a.out.resolve();dasm=a.dasm.resolve();assert not out.exists();assert hashlib.sha256(dasm.read_bytes()).hexdigest()=='cfb23732297a4fe1c8d4a78d44206037d97733aedb2772503bbf029a4aa91291'
out.mkdir();(out/'kit/bin').mkdir(parents=True);shutil.copy2(dasm,out/'kit/bin/dasm');tree=out/'source';tree.mkdir()
with zipfile.ZipFile(src/'exact_E1E_source.zip') as z:
 assert z.testzip() is None
 for x in z.infolist():
  path=Path(x.filename);assert not path.is_absolute() and '..' not in path.parts
  if x.is_dir():continue
  q=tree/path;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(z.read(x));q.chmod(0o755 if x.external_attr>>16&0o111 else 0o644)
env=dict(os.environ,PATH=str(out/'kit/bin')+':'+os.environ['PATH']);env.pop('PYTHONOPTIMIZE',None);
subprocess.run(['git','init','-q'],cwd=tree,check=True,env=env);subprocess.run(['git','-c','core.filemode=true','-c','core.autocrlf=false','add','-f','.'],cwd=tree,check=True,env=env);assert subprocess.check_output(['git','write-tree'],cwd=tree,env=env).decode().strip()=='5b3da97dffdba6ed0f574ac967e8c88b17ca27fe'
subprocess.run(['python','tools/build_rc5_e1e.py',str(out/'native_base')],cwd=tree,env=env,check=True);shutil.copy2(src/'build_flow_opt.py',out/'build_flow_opt.py');subprocess.run(['python',str(out/'build_flow_opt.py')],cwd=out,env=env,check=True)
assert hashlib.sha256((out/'FLOW_OPT/FLOW_OPT.bin').read_bytes()).hexdigest()=='bebf9f03ae23a8970ec30a2f6fd62d951059ff91c7bca8bba294bae5bd1c171f';print('EXACT EXPERIMENTAL FLOW OPT REPRODUCTION PASS')
