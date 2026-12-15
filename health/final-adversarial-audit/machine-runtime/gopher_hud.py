#!/usr/bin/env python3
"""Injected HUD modes vs documented glyph mapping, actual Gopher F6.
ROM table data provides glyph bits; the six digit-to-column mapping is specified independently.
"""
import os,re,json,pathlib,subprocess,hashlib
root=pathlib.Path('.').resolve();rom=root/'static/candidate/a/I_MINT_LANE_NTSC.bin';binary=pathlib.Path(os.environ['ATARI_KIT'])/'bin/gopher2600';data=rom.read_bytes();assert hashlib.sha256(data).hexdigest()=='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'
b2=data[8192:12288];glyph=[b2[x:x+50] for x in (0x0f2,0x124,0x156,0x188)]; assert all(len(x)==50 for x in glyph)
def expected(n):
 d=[int(c) for c in f'{n:06d}'];return [glyph[0][d[0]*5+y] for y in range(5)]+[glyph[1][d[1]*5+y]|glyph[2][d[2]*5+y] for y in range(5)]+[glyph[2][d[3]*5+y] for y in range(5)]+[glyph[3][d[4]*5+y]|glyph[0][d[5]*5+y] for y in range(5)]
def bcd(n):return [((n//(100**i)//10)%10)*16+(n//(100**i)%10) for i in range(3)]
def run(mode,score,best):
 cfg={0x80:mode,0x81:3,0x82:2,0x83:0,0x84:0,0x85:1,0x86:8,0x87:0,0x88:bcd(score)[0],0x89:bcd(score)[1],0x8a:bcd(score)[2],0x8b:0,0x8c:0,0x8d:0,0x8e:0,0x93:200,0x94:200,0x95:200,0x96:200,0x97:0xa7,0x98:0,0x99:0,0x9a:0,0x9b:0,0x9c:0,0xa0:0,0xc5:1,0xc9:200,0xcf:0,0xd6:0,0xd7:0,0xd8:bcd(best)[0],0xd9:bcd(best)[1],0xda:bcd(best)[2]}; keys=list(range(0xaf,0xc3));commands=[f'INSERT {rom}','TV SPEC NTSC','STEP FRAME','STEP FRAME']+[f'POKE 0x{k:02X} 0x{v:02X}' for k,v in cfg.items()]+['STEP FRAME']+[f'PEEK 0x{k:02X}' for k in keys]+['PEEK 0xA8','PEEK 0xA9','PEEK 0xAA','PEEK 0xAB','PEEK 0xAC','PEEK 0xAD','TV FRAME','QUIT']; path=root/'work/closure'/f'hud_{mode}_{score}_{best}.script';path.write_text('\n'.join(commands)+'\n')
 p=subprocess.run([binary,'headless'],input=f'SCRIPT {path}\n',text=True,capture_output=True,timeout=30);log=p.stdout+p.stderr;(root/'work/closure'/f'hud_{mode}_{score}_{best}.log').write_text(log); assert p.returncode==0 and not re.search(r'^\*',log,re.M),log;seen={int(a,16):int(v,16) for a,v in re.findall(r'0x([0-9A-Fa-f]{4}) \(RAM\) = 0x([0-9A-Fa-f]{2})',log)};actual=[seen[k] for k in keys];target=score if mode==1 else best;expect=expected(target);assert actual==expect,(mode,score,best,actual,expect);return {'mode':mode,'score':score,'best':best,'display_target':target,'glyph20':actual,'scratch_A8_AD':[seen[k] for k in range(0xa8,0xae)],'status':'PASS','reachability':'injected','oracle':'ROM glyph data plus separately specified mapping'}
if __name__=='__main__':
 for mode in (0,1,2):
  for n in (0,123456,999999):print(json.dumps(run(mode,n,999999-n)),flush=True)
