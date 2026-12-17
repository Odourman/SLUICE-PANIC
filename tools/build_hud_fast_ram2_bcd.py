#!/usr/bin/env python3
"""Isolated candidate path. Qualification pending; no adoption.
Uses verified upstream and LANE deliveries, never modifies them.
"""
import argparse
import ctypes
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import build_imint_lane as lane
import build_imint as v3
from build_imint import same, require, digest, sha, strict, write, absent

ROOT = Path(__file__).resolve().parents[1]
PATCHROOT = ROOT / 'build-qualification/hud-fast-ram2-bcd'
AUTHORITY = 7780675656
ADOPTED = '7e5ed500cdc02707ce32974432b17a9e5efe2867'
EXPERIMENT = '4c2868dba1e73cd576584b1e96d0bad0837a49f9'
ROM = '3e2975caca2072e95bf54273e43fc25ccfc3def402e64e6a417090bd7d83ce0c'
PATCHES = (
    ('HUD_FAST.diff', '7656de0288006933004158708b3544508b137d41'),
    ('RAM2.diff', 'e420a6d543a9390459412b28797737f5b274fd46'),
    ('BCD_FAST.diff', '1ef5bc739e581c3a241155d5f7a43a1deaaf31c6'),
)
# Independently published delta archive d4a57152... (565/565 manifest).
# Full source, bank, symbol, normalized listing pins, both archived pairs.
PINS = (
    ('b2b3d94c697fd82b5bc480c630d380cef556cf3eab8bb2a99bab7b3fdb7374e5','3434e1c77ff95c88288a0b6545e858452691ea75d8c48e31953aa1807d98f4c3','d519dd30f4ea71f91e0df58d8687b32bd2f0d15f43e12f73285f67eef8645929','e7dfee2b45e25f4ed62fc253a0af77c79df3ae539bd2bad573f59fd79d102d38'),
    ('7d88c2da0eeb9c144e35b1c85fc96ba24ef10e705093d177fe189e4a361bb011','1fa126407ec71491c6dc41c1636351aa97101f0817da79f0d28abe139b869a53','9a4801fadf7242f1f62fa18ff9c477bb68d308576ab70ea516a61a38a0ec329e','a5303738f9e6dec17a7612af130f128907b6252dc6102f974ecb6190f66a150c'),
    ('0c5ab06ae05d58a10cf8bb4c54831bf3f3dad530e8dd1cb5d9fe3e089ed587d3','63dbe46c731af43cd701cd37edfc76d0d0e3a3553919ea51eaae97ad0add63e4','2abd80913fb96f9102f38736c96ae0a5ed262e30e8a57dab7030e40102bdeb76','438ce098416b551d49b5e777efd857e7fa804b9679ab1161fee9dc7de7d526ca'),
    ('c6df4fbb82034817efd0438895f4d0c34d4af313b547b45f936a187ec37eecdf','6af5badcc9beb5286a3a279c72dc62a830879cdb93ac77c112cc9b9464d88fd7','d120d189b472d76dc614997c10996af756d8ae63c7c4b583a840e810530f3cac','50d82127ba1b3932b1fec9e99faeee573026bc5f8b15d09699de2dbd3eb69663'),
)

def blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()

def patch_bytes(directory):
    result = []
    for name, pin in PATCHES:
        raw = (directory/name).read_bytes()
        same(blob(raw), pin, 'patch identity '+name)
        result.append(raw)
    return result

def trusted_inputs(up, base):
    same(blob((ROOT/'tools/build_imint_lane.py').read_bytes()),
         '1043a5e5704950f56f8d40f1752447bdde6a1fc4', 'legacy wrapper identity')
    lane.verify(base, up)

def apply_exact(src, raw):
    """Apply only unified hunks at exact old/new line locations, no search."""
    lines = raw.splitlines(keepends=True)
    pos = 0
    while pos < len(lines):
        old = re.fullmatch(rb'--- (?:a/)?(bank[0-3]\.asm)(?:\.base)?\n',lines[pos])
        require(old is not None, 'patch old path')
        name = old[1].decode(); pos += 1
        new = re.fullmatch(rb'\+\+\+ (?:b/)?(bank[0-3]\.asm)(?:\.candidate)?\n',lines[pos])
        require(new is not None and new[1] == old[1], 'patch new path'); pos += 1
        original = src[name].splitlines(keepends=True)
        out = []; cursor = 0
        while pos < len(lines) and lines[pos].startswith(b'@@ '):
            h = re.fullmatch(rb'@@ -(\d+),(\d+) \+(\d+),(\d+) @@\n',lines[pos])
            require(h is not None,'patch hunk header'); pos += 1
            start,count,target,newcount = map(int,h.groups()); start -= 1; target -= 1
            require(cursor <= start <= len(original), 'patch source range')
            out.extend(original[cursor:start]); same(len(out),target,'patch target location')
            before=[]; after=[]
            while pos<len(lines) and not lines[pos].startswith((b'@@ ',b'--- ')):
                line=lines[pos]; pos+=1
                require(line[:1] in (b' ',b'+',b'-'),'patch line kind')
                if line[:1]!=b'+': before.append(line[1:])
                if line[:1]!=b'-': after.append(line[1:])
            same(len(before),count,'patch old count'); same(len(after),newcount,'patch new count')
            same(original[start:start+count],before,'patch exact source hunk')
            out.extend(after); cursor=start+count
        out.extend(original[cursor:]); src[name]=b''.join(out)

def transformed(base, patches):
    src={f'bank{i}.asm':(base/f'bank{i}.asm').read_bytes() for i in range(4)}
    stages=[]
    for raw in patches:
        apply_exact(src,raw); stages.append({k:sha(v) for k,v in src.items()})
    return src,stages

def listing(path,i,origin):
    raw=path.read_bytes(); header,sep,body=raw.partition(b'\n')
    same(sep,b'\n','listing first line')
    suffix=f'/bank{i}.asm LEVEL 1 PASS {1 if i==3 else 2}'.encode()
    same(header,b'------- FILE '+os.fsencode(origin)+suffix,'listing source header')
    require(not any(x.startswith(b'------- FILE ') for x in body.split(b'\n')),'extra listing header')
    return sha(b'------- FILE ROOT'+suffix+b'\n'+body)

def check_pair(d,base,patches,origin):
    src,stages=transformed(base,patches)
    banks=[]
    for i, pins in enumerate(PINS):
        p=d/f'bank{i}'; name=f'bank{i}.asm'
        same(p.with_suffix('.asm').read_bytes(),src[name],'source transform')
        same((digest(p.with_suffix('.asm')),digest(p.with_suffix('.bin')),
              digest(p.with_suffix('.sym')),listing(p.with_suffix('.lst'),i,origin)),pins,'frozen native output')
        b=p.with_suffix('.bin').read_bytes(); same(len(b),4096,'bank size'); banks.append(b)
        same(b[-64:],(base/f'NTSC_bank{i}.bin').read_bytes()[-64:],'F6 tail')
    rom=(d/'rom.bin').read_bytes()
    same(len(rom),16384,'ROM length'); same(sha(rom),ROM,'candidate ROM'); same(b''.join(banks),rom,'bank order')
    return stages

def expected_record(stage,td,n,i):
    origin=Path(td['workspace'])/'stage'/n; p=origin/f'bank{i}'; tool=td['tools']['dasm']
    log=f'{n}/bank{i}.log'; raw=(stage/log).read_bytes()
    same(raw,b'\nComplete. (0)\n','native transcript')
    return dict(pair=n,bank=i,cwd=str(origin),argv=[tool['path'],str(p.with_suffix('.asm')),
        '-f3','-DTV=0',f'-o{p}.bin',f'-l{p}.lst',f'-s{p}.sym'],
        tool=tool,profile=td['profile'],controlled_path=td['controlled_path'],returncode=0,
        input_sha256=digest(stage/n/f'bank{i}.asm'),
        outputs={f'bank{i}.{ext}':digest(stage/n/f'bank{i}.{ext}') for ext in ('bin','lst','sym')},
        log=log,stdout_sha256=sha(raw),stderr_sha256=sha(b''))

def receipt(stage,up,base,td,stages):
    return dict(schema='fish-sluice.hud-fast-ram2-bcd.native.v1',authority=AUTHORITY,
        adopted=ADOPTED,experiment=EXPERIMENT,variant='HUD_FAST_RAM2_BCD',format='NTSC F6',
        bytes=16384,rom_sha256=ROM,bank_sha256=[p[1] for p in PINS],
        normalized_listing_sha256=[p[3] for p in PINS],patch_blobs=dict(PATCHES),
        upstream_manifest=digest(up/'manifest.json'),lane_manifest=digest(base/'manifest.json'),
        upstream_receipt=digest(up/'receipt.json'),lane_receipt=digest(base/'receipt.json'),
        profile=td['profile'],tools_sha256=digest(stage/'tools.json'),
        processes_sha256=digest(stage/'processes.json'),wrapper_sha256=digest(Path(__file__)),
        transforms=stages)

def verify(stage,up,base):
    trusted_inputs(up,base)
    patches=patch_bytes(stage/'patches')
    td=strict(stage/'tools.json')
    same(td,v3.qualified_tools(td['workspace'],None),'qualified tool profile')
    for role,tool in td['tools'].items():
        v3.validate_tool_bytes((stage/'tool-evidence'/role).read_bytes(),tool)
    stages={n:check_pair(stage/n,base/n,patches,Path(td['workspace'])/'stage'/n) for n in ('a','b')}
    same(strict(stage/'processes.json'),[expected_record(stage,td,n,i) for n in ('a','b') for i in range(4)],'process records')
    same(strict(stage/'receipt.json'),receipt(stage,up,base,td,stages),'receipt')
    files={'tools.json','processes.json','receipt.json'}|{f'patches/{n}' for n,_ in PATCHES}|{f'tool-evidence/{r}' for r in td['tools']}
    files|={f'{n}/rom.bin' for n in ('a','b')}|{f'{n}/bank{i}.{e}' for n in ('a','b') for i in range(4) for e in ('asm','bin','sym','lst','log')}
    same(set(v3.inventory(stage)),files,'inventory')
    same(strict(stage/'manifest.json'),v3.inventory(stage),'manifest')

def build(up,base,dasm,out):
    trusted_inputs(up,base); absent(out); patches=patch_bytes(PATCHROOT)
    with tempfile.TemporaryDirectory(prefix='.imint-',dir=out.parent) as tmp:
        w=Path(tmp); env=v3.environment(w,dasm); stage=w/'stage'; stage.mkdir()
        td=v3.tool_snapshot(stage,w,env,None)
        (stage/'patches').mkdir()
        for (name,_),raw in zip(PATCHES,patches): (stage/'patches'/name).write_bytes(raw)
        records=[]; stages={}
        for n in ('a','b'):
            d=stage/n; d.mkdir()
            src,stages[n]=transformed(base/n,patches)
            for name,raw in src.items(): (d/name).write_bytes(raw)
            for i in range(4):
                p=d/f'bank{i}'; tool=td['tools']['dasm']; exe=Path(tool['path'])
                same(digest(exe),tool['sha256'],'pre tool hash')
                argv=[str(exe),str(p.with_suffix('.asm')),'-f3','-DTV=0',f'-o{p}.bin',f'-l{p}.lst',f'-s{p}.sym']
                q=subprocess.run(argv,cwd=d,env=env,capture_output=True,timeout=180)
                p.with_suffix('.log').write_bytes(q.stdout+q.stderr)
                same(q.returncode,0,'native exit'); same(digest(exe),tool['sha256'],'post tool hash')
                rec=expected_record(stage,td,n,i)
                same(rec['argv'],argv,'actual argv'); same(rec['stdout_sha256'],sha(q.stdout),'actual stdout')
                same(rec['stderr_sha256'],sha(q.stderr),'actual stderr')
                records.append(rec)
            (d/'rom.bin').write_bytes(b''.join((d/f'bank{i}.bin').read_bytes() for i in range(4)))
            check_pair(d,base/n,patches,d)
        write(stage/'processes.json',records)
        write(stage/'receipt.json',receipt(stage,up,base,td,stages))
        write(stage/'manifest.json',v3.inventory(stage)); verify(stage,up,base)
        f=ctypes.CDLL(None,use_errno=True).renameat2
        f.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]; f.restype=ctypes.c_int
        if f(-100,os.fsencode(stage),-100,os.fsencode(out),1): raise OSError(ctypes.get_errno(),'atomic publication rejected')

def main():
    p=argparse.ArgumentParser(); s=p.add_subparsers(dest='cmd',required=True)
    for name in ('build','verify'):
        c=s.add_parser(name); c.add_argument('upstream',type=Path); c.add_argument('lane',type=Path)
        if name=='build': c.add_argument('dasm',type=Path)
        c.add_argument('out',type=Path)
    a=p.parse_args()
    if a.cmd=='build': build(a.upstream.resolve(),a.lane.resolve(),a.dasm.resolve(),a.out.absolute())
    else: verify(a.out.resolve(),a.upstream.resolve(),a.lane.resolve())
    print('HUD_FAST_RAM2_BCD_NATIVE_GATE_PASS')
if __name__=='__main__':
    try: main()
    except Exception as e: print('REJECTED:',e,file=sys.stderr); sys.exit(1)
