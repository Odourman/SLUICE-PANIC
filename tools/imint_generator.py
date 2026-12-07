#!/usr/bin/env python3
"""Candidate-only source overlay: apply the exact authorized unified diff before DASM."""
from pathlib import Path
import hashlib, subprocess, shutil

def require(v,msg):
    if not v: raise ValueError(msg)

def generate(base: Path, dest: Path, spec: Path):
    require(not dest.exists(), 'stale candidate directory')
    require(hashlib.sha256(spec.read_bytes()).hexdigest()==SPEC_SHA,'source diff identity')
    dest.mkdir()
    for i in range(4): shutil.copyfile(base/f'bank{i}.asm',dest/f'bank{i}.asm')
    p=subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(spec.resolve())],cwd=dest,capture_output=True,text=True,check=True)
    require('offset' not in p.stdout.lower() and 'fuzz' not in p.stdout.lower(),'nonexact patch')
    return p.stdout

SPEC_SHA = 'eb1ce16debb65ee3891753c0bfaf44fef1425fc52d4f54e28f3ce65cdd571c12'
