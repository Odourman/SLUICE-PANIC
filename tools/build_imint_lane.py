#!/usr/bin/env python3
"""Bounded local I_MINT_LANE derivative. Requires the adopted, unchanged v3 upstream builder.
Build upstream first with its exact qualified source ZIP; no runtime or adoption claim.
"""
import argparse, ctypes, hashlib, os, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_imint as v3
from build_imint import same, require, digest, sha, strict, write, absent, norm
BASE='dbc967f484f83f2a05f2a5d2c974bac3db788eab'
TREE='a80b5d86a7517b8e2d6bab491546c3f5d8be935a'
MINT='c41086b4911f3ab9ad26437a8c810b027dc723ef9a0ef221ce770740c8bdab7f'
LANE='9a4815342d21be87f52f5e22ddad27494d219722eb744105c168de73a47c9dde'
PATCH='08a324497d32328195d87247399584ac161d9fa98a55c34e872a1045561ab57f'
CHANGES=[(0x1431,0xa5,0xa6),(0x1433,0xc9,0xe0),(0x1438,0x9a,0x9c)]
# Frozen complete normalized listings, independently rederived from the five
# genuine HEALTH and independent native outputs (authority #7531593904).
LISTING_PINS=(
    'ad516ea05207fbb00136b361323a64f79a53657e983c231bb5e164e6346000e7',
    'f91debef7f6c0bb5f7f09beffcf42f7f56b692e85d01f42b383afc72d0214f7e',
    'e49475e1a1222fc2ea096239923b846ea05687c0edbba258a4c278b129bf0001',
    '86db8399abf13c929db758ced41edff65f57dc92eea30e2f260b613637af30c6',
)
NAME='I_MINT_LANE_NTSC.bin'
ASM=lambda i:f'bank{i}.asm'
NATIVE=lambda i:[f'NTSC_bank{i}.{ext}' for ext in ('bin','lst','sym')]
FILES=[ASM(i) for i in range(4)]+[p for i in range(4) for p in NATIVE(i)]+[NAME]
PINS={'tools/build_imint.py': 'f26a53ddd5bd3c86da277c857680e47da66deeeecd8891b448ed542d0b151621', 'tools/imint_generator.py': 'dbfc57d0910eb0b727f006dbc0b60501aee924c3ef7b9342f7604970238b0c72', 'graphics/imint-spec/RECOMMENDED_SOURCE.diff': 'eb1ce16debb65ee3891753c0bfaf44fef1425fc52d4f54e28f3ce65cdd571c12', 'graphics/imint-spec/byte_changes.tsv': 'c01f3041d19ee96992869cc0ba413bf0c645fd102f6cbd61c36a14728ad713b6'}

def check_adopted():
    v3.host();require(v3.context() is None,'local qualified path only')
    for rel,h in PINS.items():same(digest(v3.ROOT/rel),h,'adopted source mismatch '+rel)

def transform(s):
    old='LaneStart:\n    ldx lane\n    lda #$21'
    new='LaneStart:\n    ldx lane\nLaneStartReady:\n    lda #$21'
    old2='    inc lane\n    lda lane\n    cmp #4\n    beq Footer\n    jmp LaneStart\n'
    new2='    inc lane\n    ldx lane\n    cpx #4\n    beq Footer\n    jmp LaneStartReady\n'
    same(s.count(old),1,'lane start source');same(s.count(old2),1,'lane transition source')
    return s.replace(old,new).replace(old2,new2)

def sym(p):
    import re
    return {k:int(h,16) for k,h in re.findall(r'^(\w+)\s+([0-9a-fA-F]{4})\b',p.read_text(),re.M)}

def validate_listing(p,i,origin=None):
    # The qualified single-source DASM listing has exactly one FILE header.
    # Check its raw path before normalization against the reconstructed argv/cwd.
    raw=p.read_bytes();header,sep,body=raw.partition(b'\n')
    require(sep==b'\n' and header.startswith(b'------- FILE '),'listing header missing')
    require(not any(line.startswith(b'------- FILE ') for line in body.split(b'\n')),'extra listing header')
    if origin is not None:
        same(header,f'------- FILE {origin}/bank{i}.asm LEVEL 1 PASS {1 if i==3 else 2}'.encode(),'listing actual source location')
    # The inherited normalization changes only the source path; the full
    # normalized transcript, including bank/pass, must equal a frozen pin.
    same(sha(norm(p)),LISTING_PINS[i],f'bank {i} complete normalized listing')


def validate_pair(m,d):
    ref=v3.validate_version(m,'mint');data=(d/NAME).read_bytes()
    same(len(data),16384,'candidate size');same(sha(data),LANE,'candidate SHA256')
    banks=[(d/f'NTSC_bank{i}.bin').read_bytes() for i in range(4)]
    same([len(b) for b in banks],[4096]*4,'bank sizes');same(b''.join(banks),data,'bank order')
    same([(i,x,y) for i,(x,y) in enumerate(zip(ref,data)) if x!=y],CHANGES,'exact 3 byte delta')
    for i,b in enumerate(banks):
        same(b[0xfc0:],ref[i*4096+0xfc0:(i+1)*4096],'F6 tail')
        s=(m/ASM(i)).read_text();same((d/ASM(i)).read_text(),transform(s) if i==1 else s,'source exact transform')
        a,bb=sym(m/f'NTSC_bank{i}.sym'),sym(d/f'NTSC_bank{i}.sym')
        if i==1:
            same(bb.pop('LaneStartReady'),a['LaneStart']+2,'new label address')
        same(a,bb,'all existing symbol addresses')
        validate_listing(d/f'NTSC_bank{i}.lst',i)
        if i!=1:same(norm(d/f'NTSC_bank{i}.lst'),norm(m/f'NTSC_bank{i}.lst'),'unchanged bank listing')
    return [sha(x) for x in banks]

def expected_records(stage,up,td):
    w=Path(td['workspace']);tools=td['tools'];records=[]
    for n in ('a','b'):
        d=stage/n;m=up/n/'mint';origin=w/'stage'/n
        for op,i in [('patch',None)]+[('assemble',i) for i in range(4)]:
            role='patch' if op=='patch' else 'dasm';tool=tools[role]
            if op=='patch':
                argv=[tool['path'],'--batch','--forward','--fuzz=0','-p0','-i',str(w/'stage/source.diff')];inputs={ASM(j):digest(m/ASM(j)) for j in range(4)};inputs['source.diff']=PATCH
                outputs={ASM(j):digest(d/ASM(j)) for j in range(4)};log=f'{n}/patch.log';raw=b'patching file bank1.asm\n'
            else:
                validate_listing(d/f'NTSC_bank{i}.lst',i,origin)
                stem=origin/f'NTSC_bank{i}';argv=[tool['path'],str(origin/ASM(i)),'-f3','-DTV=0',f'-o{stem}.bin',f'-l{stem}.lst',f'-s{stem}.sym'];inputs={ASM(i):digest(d/ASM(i))};outputs={p:digest(d/p) for p in NATIVE(i)};log=f'{n}/NTSC_bank{i}.log';raw=b'\nComplete. (0)\n'
            same((stage/log).read_bytes(),raw,'complete process transcript '+log)
            records.append(dict(pair=n,operation=op,bank=i,argv=argv,cwd=str(origin),tool=tool,controlled_path=td['controlled_path'],returncode=0,inputs=inputs,outputs=outputs,log=log,stdout_sha256=sha(raw),stderr_sha256=sha(b''),log_sha256=sha(raw)))
    return records

def receipt(stage,up,td):
    bank_hashes=validate_pair(up/'a/mint',stage/'a');same(validate_pair(up/'b/mint',stage/'b'),bank_hashes,'double bank hashes')
    for name in FILES:
        a,b=stage/'a'/name,stage/'b'/name
        same(norm(a) if name.endswith('.lst') else a.read_bytes(),norm(b) if name.endswith('.lst') else b.read_bytes(),'repeat '+name)
    e=(up/'a/base'/v3.NAME['base']).read_bytes();c=(stage/'a'/NAME).read_bytes();counts=[sum(x!=y for x,y in zip(e[i*4096:(i+1)*4096],c[i*4096:(i+1)*4096])) for i in range(4)];same(counts,[0,37,4,0],'E1E delta')
    return dict(schema='fish-sluice.imint-lane.native.v1',candidate='I_MINT_LANE',authority=7523004057,adopted_commit=BASE,adopted_tree=TREE,upstream_manifest_sha256=digest(up/'manifest.json'),upstream_receipt_sha256=digest(up/'receipt.json'),source_zip_sha256=digest(up/'source.zip'),patch_sha256=PATCH,wrapper_sha256=digest(Path(__file__)),tool_profile=td['profile'],tools_sha256=digest(stage/'tools.json'),processes_sha256=digest(stage/'processes.json'),reference=MINT,candidate_sha256=LANE,bank_hashes=bank_hashes,bytes=16384,diff=CHANGES,delta_e1e=counts,status='NATIVE_VALIDATED_LAB_NOT_ADOPTED')

def verify(stage,up):
    check_adopted();v3.verify(up,None);same(digest(stage/'source.diff'),PATCH,'approved patch')
    td=strict(stage/'tools.json');same(td,v3.qualified_tools(td['workspace'],None),'qualified tool profile')
    for k,t in td['tools'].items():v3.validate_tool_bytes((stage/'tool-evidence'/k).read_bytes(),t)
    for n in ('a','b'):validate_pair(up/n/'mint',stage/n)
    expected=expected_records(stage,up,td);same(strict(stage/'processes.json'),expected,'ordered process evidence')
    same(strict(stage/'receipt.json'),__import__('json').loads(__import__('json').dumps(receipt(stage,up,td))),'receipt')
    files={'source.diff','tools.json','processes.json','receipt.json','tool-evidence/python','tool-evidence/dasm','tool-evidence/patch'}|{f'{n}/{f}' for n in ('a','b') for f in FILES+['patch.log']+[f'NTSC_bank{i}.log' for i in range(4)]}
    same(set(v3.inventory(stage)),files,'inventory');same(strict(stage/'manifest.json'),v3.inventory(stage),'manifest')

def build(up,dasm,patch,out):
    check_adopted();absent(out);v3.verify(up,None);same(digest(patch),PATCH,'approved patch');same(digest(dasm),v3.DASM,'qualified DASM')
    with tempfile.TemporaryDirectory(prefix='.imint-',dir=out.parent) as tmp:
        w=Path(tmp);env=v3.environment(w,dasm);stage=w/'stage';stage.mkdir();td=v3.tool_snapshot(stage,w,env,None);shutil.copyfile(patch,stage/'source.diff');records=[]
        def execute(n,op,i,argv,cwd,inputs,outputs,log):
            role='patch' if op=='patch' else 'dasm';t=td['tools'][role];exe=Path(argv[0]).resolve(strict=True);same(str(exe),t['resolved_path'],'tool path');same(digest(exe),t['sha256'],'pre tool hash');same(env['PATH'],td['controlled_path'],'PATH');q=subprocess.run(argv,cwd=cwd,env=env,capture_output=True,timeout=180);(stage/log).write_bytes(q.stdout+q.stderr);same(q.returncode,0,'process exit');same(digest(exe),t['sha256'],'post tool hash');records.append(dict(pair=n,operation=op,bank=i,argv=argv,cwd=str(cwd),tool=t,controlled_path=env['PATH'],returncode=q.returncode,inputs=inputs,outputs=outputs(),log=log,stdout_sha256=sha(q.stdout),stderr_sha256=sha(q.stderr),log_sha256=sha(q.stdout+q.stderr)))
        for n in ('a','b'):
            m=up/n/'mint';d=stage/n;d.mkdir()
            for i in range(4):shutil.copyfile(m/ASM(i),d/ASM(i))
            inputs={ASM(i):digest(d/ASM(i)) for i in range(4)};inputs['source.diff']=PATCH
            execute(n,'patch',None,[td['tools']['patch']['path'],'--batch','--forward','--fuzz=0','-p0','-i',str(stage/'source.diff')],d,inputs,lambda:{ASM(j):digest(d/ASM(j)) for j in range(4)},f'{n}/patch.log')
            for i in range(4):
                stem=d/f'NTSC_bank{i}';execute(n,'assemble',i,[td['tools']['dasm']['path'],str(d/ASM(i)),'-f3','-DTV=0',f'-o{stem}.bin',f'-l{stem}.lst',f'-s{stem}.sym'],d,{ASM(i):digest(d/ASM(i))},lambda:{p:digest(d/p) for p in NATIVE(i)},f'{n}/NTSC_bank{i}.log')
            (d/NAME).write_bytes(b''.join((d/f'NTSC_bank{i}.bin').read_bytes() for i in range(4)));validate_pair(m,d)
        write(stage/'processes.json',records);write(stage/'receipt.json',receipt(stage,up,td));write(stage/'manifest.json',v3.inventory(stage));verify(stage,up)
        f=ctypes.CDLL(None,use_errno=True).renameat2;f.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];f.restype=ctypes.c_int
        if f(-100,os.fsencode(stage),-100,os.fsencode(out),1):raise OSError(ctypes.get_errno(),'atomic no-replace rejected')

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True);b=sub.add_parser('build');b.add_argument('upstream',type=Path);b.add_argument('dasm',type=Path);b.add_argument('patch',type=Path);b.add_argument('out',type=Path);v=sub.add_parser('verify');v.add_argument('out',type=Path);v.add_argument('upstream',type=Path);a=p.parse_args()
    if a.cmd=='build':build(a.upstream.resolve(),a.dasm.resolve(),a.patch.resolve(),a.out.absolute())
    else:verify(a.out.resolve(),a.upstream.resolve())
    print('IMINT_LANE_NATIVE_GATE_PASS')
if __name__=='__main__':
    try:main()
    except Exception as e:print('REJECTED:',e,file=sys.stderr);sys.exit(1)
