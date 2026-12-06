import sys,subprocess,hashlib,os,concurrent.futures,pathlib
from agents import ROM,SO,OUT
P=OUT/'testtools/tools/forced_flow.py'
def run(v,historical):
 out=OUT/'forced'/v/('historical' if historical else 'mixed');out.mkdir(parents=True,exist_ok=True);rom=ROM[v];env=dict(os.environ,BAL_ROM=str(rom),BAL_SHA=hashlib.sha256(rom.read_bytes()).hexdigest());args=[sys.executable,str(P),str(SO),str(out)]+(['historical'] if historical else [])
 with (out/'run.log').open('w') as f: r=subprocess.run(args,env=env,stdout=f,stderr=subprocess.STDOUT)
 print(v,historical,r.returncode,flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(lambda x:run(*x),[(v,h) for v in ROM for h in (True,False)]))
