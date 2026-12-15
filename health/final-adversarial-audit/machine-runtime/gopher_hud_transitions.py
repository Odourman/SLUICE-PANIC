#!/usr/bin/env python3
"""HUD cache & mode transitions under explicit debugger RAM injections."""
import os,re,json,pathlib,subprocess,hashlib
from gopher_hud import expected,bcd
root=pathlib.Path('.').resolve();rom=root/'static/candidate/a/I_MINT_LANE_NTSC.bin';binary=pathlib.Path(os.environ['ATARI_KIT'])/'bin/gopher2600';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'
cmd=[f'INSERT {rom}','TV SPEC NTSC','STEP FRAME','STEP FRAME'];keys=list(range(0xaf,0xc3));base={0x80:1,0x81:3,0x82:2,0x83:0,0x84:0,0x85:1,0x86:8,0x87:0,0x8b:0,0x8c:0,0x8d:0,0x8e:0,0x93:200,0x94:200,0x95:200,0x96:200,0x97:0xa7,0x98:0,0x99:0,0x9a:0,0x9b:0,0x9c:0,0xa0:0,0xc5:1,0xc9:200,0xcf:0,0xd6:0,0xd7:0,0xd8:0x99,0xd9:0x99,0xda:0x99}
def put(d):cmd.extend(f'POKE 0x{k:02X} 0x{v:02X}' for k,v in d.items())
def score(n):return {0x88:bcd(n)[0],0x89:bcd(n)[1],0x8a:bcd(n)[2]}
def snapshot():cmd.append('STEP FRAME');cmd.extend(f'PEEK 0x{k:02X}' for k in keys)
put(base);put(score(123456));snapshot();put(score(654321));snapshot();put({0x80:2,0xa0:0});snapshot();put({0x80:0});snapshot();cmd+=['PANEL HOLD RESET','STEP FRAME','PANEL RELEASE RESET'];snapshot();cmd+=['QUIT'];path=root/'work/closure/hud_transitions.script';path.write_text('\n'.join(cmd)+'\n');p=subprocess.run([binary,'headless'],input=f'SCRIPT {path}\n',text=True,capture_output=True,timeout=45);log=p.stdout+p.stderr;(root/'work/closure/hud_transitions.log').write_text(log);assert p.returncode==0 and not re.search(r'^\*',log,re.M),(p.returncode,log);vals=[int(v,16) for a,v in re.findall(r'0x([0-9A-Fa-f]{4}) \(RAM\) = 0x([0-9A-Fa-f]{2})',log)];assert len(vals)==100,len(vals);targets=[123456,654321,999999,999999,0]; labels=['gameplay initial','gameplay score change','game over BEST','title BEST','console RESET score'];results=[]
for i,(label,n) in enumerate(zip(labels,targets)):
 actual=vals[i*20:(i+1)*20];expect=expected(n);assert actual==expect,(label,actual,expect);results.append({'transition':label,'expected':n,'glyph20':actual,'status':'PASS'})
print(json.dumps({'cases':results,'scope':'RAM-injected transitions, reset via console, ROM glyph data oracle'}))
