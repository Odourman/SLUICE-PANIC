#!/usr/bin/env python3
"""Bounded tool-profile regression. Mutants are data only and never executed."""
import argparse, copy, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_imint as b
from test_imint_semantic import cli,check,rebind

def change_tool(d,role='patch',updates=None,raw=None):
    td=b.strict(d/'tools.json');t=td['tools'][role];f=d/'tool-evidence'/role
    if raw is not None:f.write_bytes(raw);t['sha256']=b.digest(f)
    if updates:t.update(updates)
    b.write(d/'tools.json',td)
    rs=b.strict(d/'processes.json')
    for r in rs:
        if r['operation']=={'patch':'patch','python':'generator','dasm':'assemble'}[role]:r['tool']=copy.deepcopy(t)
    b.write(d/'processes.json',rs);rebind(d)

def change_top(d,**updates):
    td=b.strict(d/'tools.json');td.update(updates);b.write(d/'tools.json',td)
    rs=b.strict(d/'processes.json')
    for r in rs:
        for k in ('profile','controlled_path'):
            if k in updates:r[k]=updates[k]
    b.write(d/'processes.json',rs);rebind(d)

def cases(root):
    raw=(root/'tool-evidence/patch').read_bytes();false=Path('/bin/false').read_bytes();td=b.strict(root/'tools.json')
    badarch=bytearray(raw);badarch[18:20]=(183).to_bytes(2,'little')
    badhash=bytearray(raw);badhash[-1]^=1
    badsegment=bytearray(raw);badsegment[32:40]=(len(raw)+1).to_bytes(8,'little')
    def swap(d):
        x=b.strict(d/'tools.json')['tools'];py=(d/'tool-evidence/python').read_bytes();pa=(d/'tool-evidence/patch').read_bytes()
        change_tool(d,'python',updates={'version':x['patch']['version']},raw=pa);change_tool(d,'patch',updates={'version':x['python']['version']},raw=py)
    def argv(d):
        rs=b.strict(d/'processes.json');rs[1]['argv'][0]='/bin/false';b.write(d/'processes.json',rs);rebind(d)
    def argv_relabel(d):
        change_tool(d,updates={'path':'/bin/false','resolved_path':'/bin/false'});argv(d)
    return [
      ('original_invalid_elf_22',lambda d:change_tool(d,raw=b'\x7fELF\nnot an executable')),
      ('original_false_path',lambda d:change_tool(d,updates={'path':'/bin/false','resolved_path':'/bin/false'})),
      ('original_false_bytes_and_path',lambda d:change_tool(d,updates={'path':'/bin/false','resolved_path':'/bin/false'},raw=false)),
      ('false_relabelled_patch_at_valid_path',lambda d:change_tool(d,raw=false)),
      ('valid_path_wrong_binary',lambda d:change_tool(d,raw=(root/'tool-evidence/dasm').read_bytes())),
      ('swapped_python_patch',swap),
      ('truncated_elf_header',lambda d:change_tool(d,raw=raw[:16])),
      ('truncated_elf_tables',lambda d:change_tool(d,raw=raw[:len(raw)//2])),
      ('wrong_elf_machine',lambda d:change_tool(d,raw=bytes(badarch))),
      ('invalid_elf_program_table',lambda d:change_tool(d,raw=bytes(badsegment))),
      ('unknown_binary_digest',lambda d:change_tool(d,raw=bytes(badhash))),
      ('wrong_role',lambda d:change_tool(d,updates={'role':'python'})),
      ('wrong_version',lambda d:change_tool(d,updates={'version':'GNU patch 99.0'})),
      ('wrong_declared_path',lambda d:change_tool(d,updates={'path':'/tmp/patch'})),
      ('wrong_resolved_path',lambda d:change_tool(d,updates={'resolved_path':'/bin/false'})),
      ('wrong_profile',lambda d:change_top(d,profile='unqualified-linux')),
      ('wrong_profile_known_other_context',lambda d:change_top(d,profile='ci-ubuntu2404-3123' if td['profile']=='local-3135' else 'local-3135')),
      ('wrong_controlled_path',lambda d:change_top(d,controlled_path='/tmp:/usr/bin:/bin')),
      ('wrong_python_version',lambda d:change_top(d,python_version='3.99.0')),
      ('wrong_argv_executable',argv),
      ('coordinated_path_and_argv',argv_relabel),
      ('wrong_probe_argv',lambda d:change_tool(d,updates={'probe_argv':['/usr/bin/patch','--help']})),
      ('wrong_probe_exit',lambda d:change_tool(d,updates={'probe_returncode':False})),
      ('wrong_dasm_snapshot',lambda d:change_tool(d,'dasm',raw=false)),
    ]

def run(root,out):
    ctx=b.strict(root/'receipt.json')['ci_context'];rows=[]
    with tempfile.TemporaryDirectory() as t:
        w=Path(t);c=w/'context.json';b.write(c,ctx)
        q=cli(['verify',root,'--context',c]);check(q,0)
        for name,fn in cases(root):
            d=w/'case';shutil.copytree(root,d);fn(d);q=cli(['verify',d,'--context',c]);check(q,1);rows.append(dict(case=name,**q));shutil.rmtree(d)
        # Consumer challenges use a real fresh CI build repacked with explicitly
        # diagnostic, rehashed metadata. No claim these are authentic API replies.
        if ctx is not None:
            for name,fn in [('positive',lambda d:None)]+cases(root):
                d=w/'case';shutil.copytree(root,d);fn(d);a=w/'archive.zip'
                with zipfile.ZipFile(a,'w',zipfile.ZIP_DEFLATED) as z:
                    for p in sorted(d.rglob('*')):
                        if p.is_file():z.write(p,p.relative_to(d))
                r={'id':ctx['run_id'],'run_attempt':ctx['run_attempt'],'head_sha':ctx['head_sha'],'repository':{'full_name':b.REPO},'path':b.WORKFLOW,'status':'completed','conclusion':'success'}
                m={'id':123,'size_in_bytes':a.stat().st_size,'name':f"IMINT_SEMANTIC_VALIDATED_{ctx['run_id']}_{ctx['run_attempt']}",'workflow_run':{'id':ctx['run_id'],'head_sha':ctx['head_sha']},'expired':False,'digest':'sha256:'+b.digest(a)}
                b.write(w/'run.json',r);b.write(w/'artifact.json',m);b.write(w/'expected.json',{'id':m['id'],'size_in_bytes':m['size_in_bytes']})
                q=cli(['consumer',a,c,w/'run.json',w/'artifact.json',w/'expected.json']);check(q,0 if name=='positive' else 1);rows.append(dict(case='consumer_'+name,**q));shutil.rmtree(d);a.unlink()
    b.write(out,rows);print('TOOL_NEGATIVE_PASS',sum(x['returncode']==1 for x in rows))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.root.resolve(),a.out.resolve())
