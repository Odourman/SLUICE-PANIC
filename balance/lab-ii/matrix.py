import sys, pathlib, json, concurrent.futures, itertools, traceback
from agents import run, PROFILES, OUT
combos=[('E1E',0),('FLOW_OPT',0),('CLASSIC_ONRAMP',0),('E1E',1),('FLOW_OPT',1),('EXPERT_SPEED',1),('EXPERT_GAP',1)]
if __name__=='__main__':
 seeds=[int(x) for x in sys.argv[1:]]; tasks=[(v,m,p,s,23000 if p=='precision' else 18000 if p=='typical' else 6000) for s in seeds for p in PROFILES for v,m in combos]; print('tasks',len(tasks),flush=True)
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
  fs={ex.submit(run,*a):a for a in tasks}
  for f in concurrent.futures.as_completed(fs):
   try:print('DONE',json.dumps(f.result()),flush=True)
   except Exception as e:print('FAIL',fs[f],repr(e),flush=True);traceback.print_exc()
 print('MATRIX_FINISHED',flush=True)
