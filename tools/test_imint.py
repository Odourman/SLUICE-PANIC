#!/usr/bin/env python3
import copy,json,os,shutil,sys,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_imint as b
root=Path(sys.argv[1]).resolve();tool=Path(sys.argv[2]).resolve();ctx=b.strict(root/'receipt.json')['ci_context'];b.verify(root,ctx);results=[]
def reject(name,fn):
    try:fn()
    except (ValueError,OSError,KeyError,TypeError,zipfile.BadZipFile) as e:results.append({'case':name,'result':'REJECTED','reason':str(e)});return
    raise RuntimeError('unexpected acceptance '+name)
def change(p):
    x=bytearray(p.read_bytes());x[0]^=1;p.write_bytes(x)
with tempfile.TemporaryDirectory() as t:
    w=Path(t)
    for name,file,mutate in [('wrong_base','a/base/SLUICE_PANIC_NTSC.bin',change),('extra_byte','a/mint/E1E_VISUAL_I_MINT_NTSC.bin',change),('instruction','a/mint/bank0.asm',lambda p:p.write_text(p.read_text().replace('sei','nop',1) if 'sei' in p.read_text() else p.read_text()+'\n nop\n')),('bank_hash','b/mint/NTSC_bank2.bin',change),('provenance','receipt.json',lambda p:b.write(p,dict(b.strict(p),base_commit='0'*40))),('typed_provenance','receipt.json',lambda p:b.write(p,dict(b.strict(p),diff_counts=[False,34,4,0]))),('manifest','manifest.json',lambda p:p.write_text('{}')),('missing_listing','a/mint/NTSC_bank0.lst',lambda p:p.unlink())]:
        d=w/name;shutil.copytree(root,d);mutate(d/file)
        if file!='manifest.json':b.write(d/'manifest.json',b.inventory(d))
        reject(name,lambda:b.verify(d,ctx))
    z=w/'bad-source.zip'
    with zipfile.ZipFile(root/'source.zip') as a,zipfile.ZipFile(z,'w') as c:
        for i in a.infolist():c.writestr(i,a.read(i)+(b'\n# unauthorized\n' if i.filename=='tools/build_rc5_e1e.py' else b''))
    reject('wrong_source_tree',lambda:b.build(z,tool,w/'bad-source-out',ctx));b.absent(w/'bad-source-out')
    reject('stale_output',lambda:b.build(root/'source.zip',tool,root,ctx))
    change_tool=w/'wrong-dasm';shutil.copyfile(tool,change_tool);change(change_tool);reject('wrong_tool',lambda:b.build(root/'source.zip',change_tool,w/'bad-tool-out',ctx));b.absent(w/'bad-tool-out')
    # CI consumer metadata rejection model using real valid payload, with separately supplied context.
    if ctx:
        archive=w/'artifact.zip'
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as zf:
            for p in root.rglob('*'):
                if p.is_file():zf.write(p,p.relative_to(root))
        r={'id':ctx['run_id'],'run_attempt':ctx['run_attempt'],'head_sha':ctx['head_sha'],'repository':{'full_name':b.REPO},'path':b.WORKFLOW,'status':'completed','conclusion':'success'}
        a={'name':f"IMINT_VALIDATED_{ctx['run_id']}_{ctx['run_attempt']}",'workflow_run':{'id':ctx['run_id'],'head_sha':ctx['head_sha']},'expired':False,'digest':'sha256:'+b.digest(archive)}
        b.consumer(archive,ctx,r,a)
        for key,value in [('status','in_progress'),('conclusion','failure'),('run_attempt',ctx['run_attempt']+1),('head_sha','0'*40)]:reject('CI_'+key,lambda:b.consumer(archive,ctx,dict(r,**{key:value}),a))
        reject('CI_missing_artifact',lambda:b.consumer(archive,ctx,r,{}))
print(json.dumps(results,indent=2));print('NEGATIVE_PASS',len(results))
