"""Run each libretro trial in its own OS process; reject prior shared-process pixel evidence."""
import sys, subprocess, concurrent.futures, pathlib, json
from agents import PROFILES,OUT
combos=[('E1E',0),('FLOW_OPT',0),('CLASSIC_ONRAMP',0),('E1E',1),('FLOW_OPT',1),('EXPERT_SPEED',1),('EXPERT_GAP',1)]
def job(t):
 v,m,p,s,n=t;args=[sys.executable,str(OUT/'agents.py'),v,str(m),p,str(s),str(n)];r=subprocess.run(args,capture_output=True,text=True)
 if r.returncode:print('FAIL',t,r.returncode,r.stdout,r.stderr,flush=True);return
 path=OUT/'agents'/f'{v}_{m}_{p}_{s}'/'result.json';a=json.loads(path.read_text());print('DONE',json.dumps({k:a[k] for k in ('variant','mode','profile','seed','active','level','score','losses','gameover','actions','combined','max_os')}),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='pixels':ts=[(v,m,'pixel',s,6000) for s in (3041,5176) for v,m in combos]
 elif sys.argv[1]=='heldout':
  # Select finals on development evidence: compare references with full profiles, late gap candidate only with profiles able to reach it.
  ts=[(v,m,p,s,23000 if p=='precision' else 18000 if p=='typical' else 6000) for s in (8127,12641) for p in PROFILES for v,m in combos if v in ('E1E','FLOW_OPT') or v=='EXPERT_GAP' and p in ('precision','typical','pixel')]
 else:raise SystemExit('Unknown campaign')
 print('TASKS',len(ts),flush=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(job,ts))
 print('ISOLATED_MATRIX_FINISHED',flush=True)
