#!/usr/bin/env python3
"""Natural idle path through Gopher RESET, gameplay, GAME OVER and RESET.
No RAM injection, no joystick or SELECT; independent expected state checkpoints.
"""
import os,hashlib,pathlib,subprocess,re,json
root=pathlib.Path('.').resolve();rom=root/'static/candidate/a/I_MINT_LANE_NTSC.bin';binary=pathlib.Path(os.environ['ATARI_KIT'])/'bin/gopher2600';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'
cmd=[f'INSERT {rom}','TV SPEC NTSC']+['STEP FRAME']*2+['PEEK 0x80','PANEL HOLD RESET','STEP FRAME','PANEL RELEASE RESET']
for i in range(20):cmd+=['STEP FRAME']*100+['PEEK 0x80','PEEK 0x81','PEEK 0x85','PEEK 0xd8','PEEK 0xd9','PEEK 0xda','TV FRAME']
cmd+=['PANEL HOLD RESET','STEP FRAME','PANEL RELEASE RESET','STEP FRAME','PEEK 0x80','PEEK 0x81','PEEK 0x85','PEEK 0xd8','PEEK 0xd9','PEEK 0xda','TV FRAME','QUIT']
script=root/'work/closure/gopher_session.script';script.write_text('\n'.join(cmd)+'\n');p=subprocess.run([binary,'headless'],input=f'SCRIPT {script}\n',text=True,capture_output=True,timeout=120);log=p.stdout+p.stderr;(root/'work/closure/gopher_session.log').write_text(log)
assert p.returncode==0 and not re.search(r'^\*',log,re.M),(p.returncode,log[-1000:]);pairs=[(int(a,16),int(v,16)) for a,v in re.findall(r'0x([0-9A-Fa-f]{4}) \(RAM\) = 0x([0-9A-Fa-f]{2})',log)];assert len(pairs)==127,len(pairs);title=pairs[0];groups=[dict(pairs[1+i*6:1+(i+1)*6]) for i in range(21)];assert title==(0x80,0);go=[(i+1)*100 for i,g in enumerate(groups[:20]) if g[0x80]==2];assert go,groups;prior=groups[19];after=groups[20];assert after[0x80]==1 and after[0x81]==3 and after[0x85]==1 and [after[x] for x in (0xd8,0xd9,0xda)]==[prior[x] for x in (0xd8,0xd9,0xda)],(prior,after)
frames=[int(x) for x in re.findall(r'top:\s*\d+, bottom:\s*\d+, total:\s*(\d+)',log)];assert len(frames)==21 and all(x==262 for x in frames),frames
print(json.dumps({'title_mode':title[1],'first_sample_gameover_at_most_frames':min(go),'gameover_samples':len(go),'samples':20,'sample_interval_frames':100,'mode_after_reset':after[0x80],'lives_after_reset':after[0x81],'level_after_reset':after[0x85],'best_before':[prior[x] for x in (0xd8,0xd9,0xda)],'best_after':[after[x] for x in (0xd8,0xd9,0xda)],'frame_samples_262':len(frames),'reset_and_idle_only':True}))
