#!/usr/bin/env python3
"""Bounded frame-count smoke: only boot/RESET, idle inputs, actual Gopher.
No guarantee of meaningful gameplay coverage or event closure.
"""
import os,hashlib,pathlib,subprocess,re,json,collections
root=pathlib.Path('.').resolve();rom=root/'static/candidate/a/I_MINT_LANE_NTSC.bin';binary=pathlib.Path(os.environ['ATARI_KIT'])/'bin/gopher2600';assert hashlib.sha256(rom.read_bytes()).hexdigest()=='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'
commands=[f'INSERT {rom}','TV SPEC NTSC','STEP FRAME','TV FRAME','PANEL HOLD RESET','STEP FRAME','PANEL RELEASE RESET','TV FRAME']+['STEP FRAME\nTV FRAME']*600+['PEEK 0x80','PEEK 0x81','PEEK 0x85','QUIT'];script=root/'work/closure/gopher_frames.script';script.write_text('\n'.join(commands)+'\n')
r=subprocess.run([binary,'headless'],input=f'SCRIPT {script}\n',text=True,capture_output=True,timeout=120);log=r.stdout+r.stderr;(root/'work/closure/gopher_frames.log').write_text(log)
assert r.returncode==0 and not re.search(r'^\*',log,re.M),(r.returncode,log[-1000:]);totals=[int(x) for x in re.findall(r'top:\s*\d+, bottom:\s*\d+, total:\s*(\d+)',log)];assert len(totals)==602,len(totals)
hist=dict(sorted(collections.Counter(totals).items()));print(json.dumps({'frame_samples':len(totals),'histogram':hist,'initial_frame':totals[0],'post_reset_frame':totals[1],'unqualified_controller':'idle only','last_peek':re.findall(r'0x[0-9A-Fa-f]{4} \(RAM\) = 0x[0-9A-Fa-f]{2}',log)}));assert all(t==262 for t in totals[1:]),hist
