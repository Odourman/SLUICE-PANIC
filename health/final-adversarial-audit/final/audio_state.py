#!/usr/bin/env python3
import os,sys,pathlib,subprocess,re,json,hashlib
sys.path.insert(0,'work/closure');from run_gopher import baseline
root=pathlib.Path('.').resolve();rom=root/'static/candidate/a/I_MINT_LANE_NTSC.bin';g=pathlib.Path(os.environ['ATARI_KIT'])/'bin/gopher2600';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'
# correct fish, incorrect bomb, single error and game-over events, all RAM injected.
cases=[('success', {0x8b:1,0x8c:0,0x94:200}),('error',{0x8b:2,0x8c:0,0x94:200}),('game_over',{0x81:1,0x8b:2,0x8c:0,0x94:200})]
for label,patch in cases:
 cfg={**baseline,**patch};commands=[f'INSERT {rom}','TV SPEC NTSC','STEP FRAME','STEP FRAME']+[f'POKE 0x{k:02X} 0x{v:02X}' for k,v in cfg.items()]+['STEP FRAME','PEEK 0xA4','PEEK 0xA5','AUDIO']+['STEP FRAME']*110+['PEEK 0xA4','PEEK 0xA5','AUDIO','QUIT'];script=root/f'work/final/audio_{label}.script';script.write_text('\n'.join(commands)+'\n');p=subprocess.run([g,'headless'],input=f'SCRIPT {script}\n',text=True,capture_output=True,timeout=60);log=p.stdout+p.stderr;(root/f'work/final/audio_{label}.log').write_text(log);assert p.returncode==0 and not re.search(r'^\*',log,re.M),(label,log); print(json.dumps({'case':label,'ram':re.findall(r'0x[0-9a-f]{4} \(RAM\) = 0x[0-9a-f]{2}',log,re.I),'audio':re.findall(r'ch0:.*ch1:.*',log),'scope':'injected TIA register states; no audio recording'}),flush=True)
