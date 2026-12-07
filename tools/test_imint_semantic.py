#!/usr/bin/env python3
"""CLI-level fault injection, disposable copies only; never publish invalid output."""
import argparse, copy, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_imint as b

def cli(args,env=None):
    p=subprocess.run([sys.executable,'-I',str(Path(b.__file__)),*map(str,args)],capture_output=True,text=True,timeout=180,env=env)
    return dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)

def check(r,code):
    b.same(r['returncode'],code,'unexpected CLI exit '+str(r))
    if code==0:b.same(r['stdout'].strip(),'IMINT_NATIVE_GATE_PASS','positive token')
    else:b.require('IMINT_NATIVE_GATE_PASS' not in r['stdout'] and 'REJECTED:' in r['stderr'],'negative token')

def rebind(d):
    r=b.strict(d/'receipt.json');r['logs']={p.relative_to(d).as_posix():b.digest(p) for p in sorted(d.rglob('*.log'))};r['processes_sha256']=b.digest(d/'processes.json');r['tools_sha256']=b.digest(d/'tools.json');b.write(d/'receipt.json',r);b.write(d/'manifest.json',b.inventory(d))

def mutate_record(d,fn):
    p=d/'processes.json';r=b.strict(p);fn(r);b.write(p,r)

def log_mutation(d,name,content):
    p=d/name;p.write_bytes(content);h=b.digest(p)
    def fn(rows):
        for r in rows:
            if r['log']==name:r['log_sha256']=r['stdout_sha256']=h
    mutate_record(d,fn)

def flip(p):
    x=bytearray(p.read_bytes());x[0]^=1;p.write_bytes(x)

def run(root,tool,out):
    ctx=b.strict(root/'receipt.json')['ci_context'];rows=[]
    with tempfile.TemporaryDirectory() as t:
        w=Path(t);c=w/'context.json';b.write(c,ctx)
        def verify(d):return cli(['verify',d,'--context',c])
        def test(name,fn,rebind_all=True):
            d=w/'case';shutil.copytree(root,d);fn(d)
            if rebind_all:rebind(d)
            q=verify(d);check(q,1);rows.append(dict(case=name,**q));shutil.rmtree(d)
        check(verify(root),0)
        for name,path,txt in [('old_assembler','a/mint/NTSC_bank0.log',b'Fatal assembly error: Complete. (17)\n'),('old_generator','a/generator.log',b'Generator failed before assembly, process exit 7\n'),('old_patch','b/patch.log',b'patch FAILED: no files patched\n')]:
            test(name,lambda d,p=path,x=txt:log_mutation(d,p,x))
        test('mixed_success_failure',lambda d:log_mutation(d,'a/mint/NTSC_bank0.log',(d/'a/mint/NTSC_bank0.log').read_bytes()+b'Fatal error\n'))
        test('truncated_generator',lambda d:log_mutation(d,'b/generator.log',(d/'b/generator.log').read_bytes()[:-1]))
        test('empty_patch',lambda d:log_mutation(d,'a/patch.log',b''))
        test('mixed_patch',lambda d:log_mutation(d,'b/patch.log',(d/'b/patch.log').read_bytes()+b'patch FAILED\n'))
        test('mixed_generator',lambda d:log_mutation(d,'a/generator.log',b'failure\n'+(d/'a/generator.log').read_bytes()))
        for name,fn in [
          ('wrong_operation',lambda r:r[0].update(operation='assemble')),
          ('missing_record',lambda r:r.pop()),('duplicate_record',lambda r:r.append(copy.deepcopy(r[0]))),
          ('reordered_records',lambda r:r.reverse()),('wrong_pair',lambda r:r[0].update(pair='b')),
          ('bool_returncode',lambda r:r[0].update(returncode=False)),('float_returncode',lambda r:r[0].update(returncode=0.0)),
          ('nonzero_returncode',lambda r:r[0].update(returncode=7)),('wrong_argv',lambda r:r[1]['argv'].append('--force')),
          ('wrong_cwd',lambda r:r[1].update(cwd='/tmp/wrong')),('wrong_bank',lambda r:r[2].update(bank=1)),
          ('wrong_tool',lambda r:r[2]['tool'].update(sha256='0'*64)),('wrong_python_identity',lambda r:r[0]['tool'].update(sha256='0'*64)),
          ('wrong_input',lambda r:r[1]['inputs'].update(spec='0'*64)),('wrong_output',lambda r:r[2]['outputs'].update({'NTSC_bank0.bin':'0'*64})),
          ('wrong_log_binding',lambda r:r[2].update(log='b/mint/NTSC_bank0.log')),
          ('wrong_stdout',lambda r:r[2].update(stdout_sha256='0'*64)),('contradictory_stderr',lambda r:r[2].update(stderr_sha256='0'*64)),
          ('unknown_record_key',lambda r:r[2].update(extra=True)),('missing_field',lambda r:r[2].pop('outputs'))]:test(name,lambda d,f=fn:mutate_record(d,f))
        test('duplicate_json_key',lambda d:(d/'processes.json').write_text((d/'processes.json').read_text().replace('"bank": null','"bank": null, "bank": null',1)))
        test('generator_report_output',lambda d:log_mutation(d,'a/generator.log',(d/'a/generator.log').read_bytes().replace(b.ROM['base'].encode(),b'0'*64)))
        def forged_listing(d):
            f=d/'a/mint/NTSC_bank0.lst';data=f.read_bytes();td=b.strict(d/'tools.json');f.write_bytes(data.replace(td['workspace'].encode(),b'/tmp/forged-workspace',1));mutate_record(d,lambda rows:rows[2]['outputs'].update({'NTSC_bank0.lst':b.digest(f)}))
        test('listing_origin_rebound',forged_listing)
        test('wrong_tool_snapshot',lambda d:flip(d/'tool-evidence/patch'))
        # Preserve the previous distinct data/receipt/build controls, now through CLI.
        for name,path in [('wrong_base','a/base/SLUICE_PANIC_NTSC.bin'),('extra_byte','a/mint/E1E_VISUAL_I_MINT_NTSC.bin'),('bank_hash','b/mint/NTSC_bank2.bin')]:test(name,lambda d,p=path:flip(d/p))
        test('instruction',lambda d:(d/'a/mint/bank0.asm').write_text((d/'a/mint/bank0.asm').read_text().replace('sei','nop',1)+'\n nop\n'))
        test('missing_listing',lambda d:(d/'a/mint/NTSC_bank0.lst').unlink())
        test('manifest',lambda d:(d/'manifest.json').write_text('{}'),False)
        for name,value in [('provenance','0'*40),('typed_provenance',False)]:
            def f(d):
                p=d/'receipt.json';r=b.strict(p)
                if name=='provenance':r['base_commit']=value
                else:r['diff_counts'][0]=value
                b.write(p,r);b.write(d/'manifest.json',b.inventory(d))
            test(name,f,False)
        z=w/'bad-source.zip'
        with zipfile.ZipFile(root/'source.zip') as a,zipfile.ZipFile(z,'w') as czip:
            for i in a.infolist():czip.writestr(i,a.read(i)+(b'\n# unauthorized\n' if i.filename=='tools/build_rc5_e1e.py' else b''))
        wt=w/'wrong-dasm';shutil.copyfile(tool,wt);flip(wt)
        for name,args in [('wrong_source_tree',['build',z,tool,w/'bad-source-out']),('stale_output',['build',root/'source.zip',tool,root]),('wrong_dasm',['build',root/'source.zip',wt,w/'bad-tool-out'])]:
            q=cli(args);check(q,1);rows.append(dict(case=name,**q))
        b.absent(w/'bad-source-out');b.absent(w/'bad-tool-out')
        # Metadata tests run against a real built CI payload; metadata here are diagnostic models.
        if ctx is not None:
            a=w/'artifact.zip'
            with zipfile.ZipFile(a,'w',zipfile.ZIP_DEFLATED) as zf:
                for p in root.rglob('*'):
                    if p.is_file():zf.write(p,p.relative_to(root))
            meta={'id':123,'size_in_bytes':a.stat().st_size,'name':f"IMINT_SEMANTIC_VALIDATED_{ctx['run_id']}_{ctx['run_attempt']}",'workflow_run':{'id':ctx['run_id'],'head_sha':ctx['head_sha']},'expired':False,'digest':'sha256:'+b.digest(a)}
            run={'id':ctx['run_id'],'run_attempt':ctx['run_attempt'],'head_sha':ctx['head_sha'],'repository':{'full_name':b.REPO},'path':b.WORKFLOW,'status':'completed','conclusion':'success'}
            e={'id':meta['id'],'size_in_bytes':meta['size_in_bytes']};b.write(w/'expected.json',e)
            def cons(r,m):
                b.write(w/'run.json',r);b.write(w/'artifact.json',m);return cli(['consumer',a,c,w/'run.json',w/'artifact.json',w/'expected.json'])
            check(cons(run,meta),0)
            for name,r,m in [('CI_status',dict(run,status='in_progress'),meta),('CI_conclusion',dict(run,conclusion='failure'),meta),('CI_attempt',dict(run,run_attempt=ctx['run_attempt']+1),meta),('CI_head',dict(run,head_sha='0'*40),meta),('CI_missing_artifact',run,{}),('CI_artifact_id',run,dict(meta,id=124)),('CI_artifact_size',run,dict(meta,size_in_bytes=meta['size_in_bytes']+1)),('CI_digest',run,dict(meta,digest='sha256:'+'0'*64)),('CI_expired',run,dict(meta,expired=True)),('CI_workflow',dict(run,path='wrong.yml'),meta),('CI_repository',dict(run,repository={'full_name':'wrong/repo'}),meta)]:
                q=cons(r,m);check(q,1);rows.append(dict(case=name,**q))
    b.same(len({r['case'] for r in rows}),len(rows),'duplicate test case');b.write(out,rows);print('SEMANTIC_NEGATIVE_PASS',len(rows))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('tool',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.root.resolve(),a.tool.resolve(),a.out.resolve())
