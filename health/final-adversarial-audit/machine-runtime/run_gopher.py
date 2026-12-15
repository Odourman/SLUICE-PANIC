#!/usr/bin/env python3
"""Gopher headless synthetic-RAM checks. Executes the exact candidate; no source patch.
Input/output validation is bounded. Positions injected; natural reachability not established.
"""
import subprocess,pathlib,hashlib,re,json,os
root=pathlib.Path('.').resolve();rom=root/'static/candidate/a/I_MINT_LANE_NTSC.bin';binary=pathlib.Path(os.environ['ATARI_KIT'])/'bin/gopher2600'
assert hashlib.sha256(rom.read_bytes()).hexdigest()=='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'
# Bank0 vars: canonical Classic baseline; SWCHB/INPT actual neutral hardware.
baseline={0x80:1,0x81:3,0x82:2,0x83:0,0x84:3,0x85:1,0x86:8,0x87:0,0x88:0,0x89:0,0x8a:0,0x8b:1,0x8c:2,0x8d:0,0x8e:0,0x8f:111,0x90:111,0x91:8,0x92:8,0x93:1,0x94:1,0x95:200,0x96:200,0x97:0xa7,0x98:0,0x99:0,0x9a:0,0x9b:0,0x9c:0,0x9f:0,0xa0:0,0xa3:0,0xa4:0,0xa5:0,0xc5:1,0xc6:0,0xc9:200,0xcf:0,0xd6:0,0xd7:0,0xd8:0,0xd9:0,0xda:0}
keys=[0x80,0x81,0x84,0x85,0x86,0x87,0x88,0x89,0x8a,0x8b,0x8c,0x8f,0x90,0xa5,0xd8,0xd9,0xda,0xdb]
def run(label,patch):
 cfg={**baseline,**patch};commands=[f'INSERT {rom}','TV SPEC NTSC','STEP FRAME','STEP FRAME','POKE 0xDB 0x5A','PEEK 0xDB']+[f'POKE 0x{k:02X} 0x{v:02X}' for k,v in cfg.items()]+['STEP FRAME']+[f'PEEK 0x{k:02X}' for k in keys]+['TV FRAME','QUIT'];script=root/'work/closure'/f'gopher_{label}.script';script.write_text('\n'.join(commands)+'\n')
 c=subprocess.run([binary,'headless'],input=f'SCRIPT {script}\n',text=True,capture_output=True,timeout=30);log=c.stdout+c.stderr;(root/'work/closure'/f'gopher_{label}.log').write_text(log)
 if c.returncode or re.search(r'^\*',log,re.M):raise RuntimeError((label,c.returncode,log))
 data={}
 for a,v in re.findall(r'0x([0-9A-Fa-f]{4}) \(RAM\) = 0x([0-9A-Fa-f]{2})',log):data[int(a,16)]=int(v,16)
 assert all(k in data for k in keys),(label,data,log)
 assert data[0xdb]==0x5a,('RAM canary',label)
 return {'label':label,'out':{f'{k:02X}':f'{data[k]:02X}' for k in keys},'frame':re.findall(r'top:.*total:.*',log),'injected_not_proven_reachable':True}
if __name__=='__main__':
 cases=[('fish_then_bomb',{}, {'81':'02','86':'06','89':'01','A5':'08'}),('bomb_then_fish',{0x8b:2,0x8c:1},{'81':'02','86':'07','89':'00','A5':'08'}),('last_life_level254',{0x81:1,0x85:254,0x86:1,0x84:1,0x8b:2,0x8c:2,0x88:0x50,0x89:0x99,0x8a:0x99},{'80':'02','81':'00','85':'FF','86':'08','87':'00','A5':'09','D8':'50','D9':'99','DA':'99'}),('last_life_level255',{0x81:1,0x85:255,0x86:1,0x84:1,0x8b:2,0x8c:2,0x88:0x50,0x89:0x99,0x8a:0x99},{'80':'02','81':'00','85':'FF','86':'08','87':'00','A5':'09','D8':'50','D9':'99','DA':'99'}),('saturation_clean_round',{0x85:4,0x86:1,0x88:0x50,0x89:0x99,0x8a:0x99},{'80':'01','81':'02','85':'05','86':'07','88':'99','89':'99','8A':'99','D8':'99','D9':'99','DA':'99'})]
 for name,patch,expected in cases:
  result=run(name,patch)
  for k,v in expected.items():assert result['out'][k]==v,(name,k,v,result)
  result['assertions']='PASS';print(json.dumps(result),flush=True)
 # Negative control: fail the comparison if points are incorrectly expected for the reversed pair.
 result=run('negative_control',{0x8b:2,0x8c:1}); assert result['out']['89']!='01';print(json.dumps({'label':'negative_control','wrong_expectation':'score 100','rejected':True,'out':result['out']}),flush=True)
