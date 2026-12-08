#!/usr/bin/env python3
"""E1E_VISUAL_I_MINT fail-closed native build and consumer gate (trusted Linux host)."""
import argparse, ctypes, hashlib, json, os, re, shutil, stat, subprocess, sys, tempfile, zipfile
from pathlib import Path, PurePosixPath
from unittest.mock import patch as intercept
import platform, struct
sys.path.insert(0,str(Path(__file__).resolve().parent))
from imint_generator import generate, require, SPEC_SHA
ROOT=Path(__file__).resolve().parents[1]
BASE='fa385d6e0305617c3cde27898a1934daf0b956a3'
TREE='5b3da97dffdba6ed0f574ac967e8c88b17ca27fe'
INFRA='78aac987379078cecedf4a2fbf137515260541e4'
DASM='cfb23732297a4fe1c8d4a78d44206037d97733aedb2772503bbf029a4aa91291'
KIT='b33c322b4671e0b8343373d859f60b34105e1941a2d64c29c8a41dd44e36794b'
ROM={'base':'8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b','mint':'c41086b4911f3ab9ad26437a8c810b027dc723ef9a0ef221ce770740c8bdab7f'}
BANK={'base':['01f3f118b751313bbd79dc1bfcb9de0d5020f1337b6b8a8b1d4b5ca21de4e924','6675c8e632cf88ee77570884f8e9c0d878d83ea1ab2f88bc73abe59eb27a128e','fe2dbc920178a221ff1de05513e68a7d25d01b66eac19d593734dff6058cf2b1','6af5badcc9beb5286a3a279c72dc62a830879cdb93ac77c112cc9b9464d88fd7'],'mint':['01f3f118b751313bbd79dc1bfcb9de0d5020f1337b6b8a8b1d4b5ca21de4e924','f7a3cbfc5137b0a09272fee9b108038f33fcedec525da3850417ad5bac89621f','14896dbdb3e8046c1ec981afff3e373d7ea2b96a495db35655ee055a34bcdba1','6af5badcc9beb5286a3a279c72dc62a830879cdb93ac77c112cc9b9464d88fd7']}
ASMSYM={'base':'d7e1f3908348b6d159ef6adbbd2c2aa555bbb1a6a76dd3778b392836e3a9ec0e','mint':'7ee96143d7a71d4b9ce0c4ec80f82e74b6e06964ac9863bb479e3cebdd176863'}
LIST={'base':'126e6e1157d128d7691af371c1a66d96ad08d2df58ce25417cb51b22fbfac3bd','mint':'924155ee46b54a83279cead1ab31de22b97697a700b69b1ccd76dec3634c6f6c'}
NAME={'base':'SLUICE_PANIC_NTSC.bin','mint':'E1E_VISUAL_I_MINT_NTSC.bin'}
REPO='Odourman/SLUICE-PANIC'; WORKFLOW='.github/workflows/imint-tool-closure.yml'
GENS=['tools/build_rc5_e1e.py','tools/build_rc5_e1d.py','tools/build_rc5_a1.py','tools/build_rc2.py','src/main.asm','graphics/V1/asm/graphics_data.inc']
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(p):return sha(p.read_bytes())
def same(a,b,msg):
    require(type(a)==type(b) and a==b,msg)
    if isinstance(a,dict):
        for k in a: same(a[k],b[k],msg)
    elif isinstance(a,(list,tuple)):
        for x,y in zip(a,b):same(x,y,msg)
def strict(p):
    def pairs(xs):
        d={}
        for k,v in xs:require(k not in d,'duplicate JSON key');d[k]=v
        return d
    return json.loads(p.read_text(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def host():require(__debug__ and sys.flags.optimize==0 and not os.environ.get('PYTHONOPTIMIZE'),'optimized Python forbidden')
def absent(p):require(not os.path.lexists(p),'existing/stale output')
def run(cmd,cwd,env,log=None):
    p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=180)
    if log:log.write_text(p.stdout+p.stderr)
    require(p.returncode==0,'process failed: '+str(cmd)+' '+p.stderr[-1000:]);return p.stdout.strip()
def unpack(zpath,dest):
    dest.mkdir();seen=set()
    with zipfile.ZipFile(zpath) as z:
        require(z.testzip() is None,'ZIP CRC')
        for i in z.infolist():
            p=PurePosixPath(i.filename);require(p.parts and not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename and '.git' not in p.parts,'unsafe path');require(p not in seen,'duplicate ZIP path');seen.add(p)
            if i.is_dir():continue
            mode=i.external_attr>>16;require(stat.S_IFMT(mode) in (0,stat.S_IFREG),'nonregular ZIP item');f=dest.joinpath(*p.parts);f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(z.read(i));f.chmod(0o755 if mode&0o111 else 0o644)
def tree(zpath,dest,env):
    unpack(zpath,dest);run(['git','init','-q'],dest,env);run(['git','-c','core.filemode=true','-c','core.autocrlf=false','add','-f','.'],dest,env);same(run(['git','write-tree'],dest,env),TREE,'wrong source tree');return {s:digest(dest/s) for s in GENS}
def environment(work,dasm):
    (work/'home').mkdir();(work/'bin').mkdir();d=work/'bin/dasm';shutil.copy2(dasm,d);require(digest(d)==DASM and os.access(d,os.X_OK),'wrong DASM binary');return {'PATH':str(work/'bin')+':/usr/bin:/bin','HOME':str(work/'home'),'LC_ALL':'C.UTF-8','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','PYTHONHASHSEED':'0'}
def norm(p):return re.sub(rb'(?m)^(------- FILE ).*?(/bank[0-3]\.asm LEVEL )',rb'\1ROOT\2',p.read_bytes())
def validate_version(d,v):
    r=(d/NAME[v]).read_bytes();same(len(r),16384,'ROM size');same(sha(r),ROM[v],'wrong ROM');bs=[(d/f'NTSC_bank{i}.bin').read_bytes() for i in range(4)];require(all(len(b)==4096 for b in bs),'bank size');same([sha(b) for b in bs],BANK[v],'bank hashes');same(b''.join(bs),r,'bank order');require(all(b[0xfc0:]==bs[0][0xfc0:] and b[-6:]==b'\xc0\xff'*3 for b in bs),'F6 tail')
    same(sha(b''.join((d/f'bank{i}.asm').read_bytes() for i in range(4))+b''.join((d/f'NTSC_bank{i}.sym').read_bytes() for i in range(4))),ASMSYM[v],'ASM/symbol hash');same(sha(b''.join(norm(d/f'NTSC_bank{i}.lst') for i in range(4))),LIST[v],'normalized listing hash');return r

def diff(a,b):return 'offset\tbank\taddress\tE1E\tvariant\n'+''.join(f'{i:04X}\t{i//4096}\t{0xf000+i%4096:04X}\t{x:02X}\t{y:02X}\n' for i,(x,y) in enumerate(zip(a,b)) if x!=y)
def context():
    if os.environ.get('GITHUB_ACTIONS')!='true':return None
    return dict(repository=os.environ['GITHUB_REPOSITORY'],workflow=os.environ['GITHUB_WORKFLOW_REF'].split('@')[0].removeprefix(REPO+'/'),head_sha=os.environ['GITHUB_SHA'],run_id=int(os.environ['GITHUB_RUN_ID']),run_attempt=int(os.environ['GITHUB_RUN_ATTEMPT']))
def checkctx(c):
    if c is None:return
    require(type(c) is dict and set(c)=={'repository','workflow','head_sha','run_id','run_attempt'},'CI context keys');same(c['repository'],REPO,'repo');same(c['workflow'],WORKFLOW,'workflow');require(type(c['head_sha']) is str and re.fullmatch('[a-f0-9]{40}',c['head_sha']),'head');require(all(type(c[k]) is int and c[k]>0 for k in ('run_id','run_attempt')),'run identity')
def inventory(root):
    require(root.is_dir() and not root.is_symlink(),'invalid output root');ps=list(root.rglob('*'));require(all(not p.is_symlink() and (p.is_dir() or p.is_file()) for p in ps),'nonregular item');return {p.relative_to(root).as_posix():digest(p) for p in ps if p.is_file() and p!=root/'manifest.json'}
def expected_files():
    names={'source.zip','receipt.json','byte_changes.tsv','RECOMMENDED_SOURCE.diff','processes.json','tools.json','tool-evidence/python','tool-evidence/patch','tool-evidence/dasm'}
    for n in ('a','b'):
        names|={f'{n}/generator.log',f'{n}/patch.log'}
        for v in ('base','mint'):
            names.add(f'{n}/{v}/{NAME[v]}')
            for i in range(4):
                names.add(f'{n}/{v}/bank{i}.asm');names.update(f'{n}/{v}/NTSC_bank{i}.{ext}' for ext in ('bin','sym','lst'))
                if v=='mint':names.add(f'{n}/{v}/NTSC_bank{i}.log')
    return names

def receipt(root,gens,ctx):
    checkctx(ctx);return dict(schema='fish-sluice.imint.native.v3',processes_sha256=digest(root/'processes.json'),tools_sha256=digest(root/'tools.json'),candidate='E1E_VISUAL_I_MINT',base_commit=BASE,base_tree=TREE,infrastructure=INFRA,approved_kit_sha256=KIT,dasm_sha256=DASM,rom=ROM,banks=BANK,asm_symbols=ASMSYM,listings=LIST,diff_counts=[0,34,4,0],source_zip_sha256=digest(root/'source.zip'),generator_inputs=gens,candidate_generator_sha256=digest(ROOT/'tools/imint_generator.py'),wrapper_sha256=digest(Path(__file__)),spec_sha256=SPEC_SHA,byte_changes_sha256=digest(ROOT/'graphics/imint-spec/byte_changes.tsv'),ci_context=ctx,status='NATIVE_VALIDATED',commands=['python -I tools/build_rc5_e1e.py <fresh base>','patch --batch --forward --fuzz=0 -p1','dasm bankN.asm -f3 -DTV=0 -o... -l... -s...'],logs={p.relative_to(root).as_posix():digest(p) for p in sorted(root.rglob('*.log'))})
def verify(root,ctx):
    host();files=inventory(root);same(set(files),expected_files(),'unexpected/missing payload');same(strict(root/'manifest.json'),files,'manifest mismatch');same(digest(root/'RECOMMENDED_SOURCE.diff'),SPEC_SHA,'spec hash');same((root/'byte_changes.tsv').read_bytes(),(ROOT/'graphics/imint-spec/byte_changes.tsv').read_bytes(),'diff spec mismatch')
    with tempfile.TemporaryDirectory() as t:
        env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null');gens=tree(root/'source.zip',Path(t)/'source',env)
    same(strict(root/'receipt.json'),receipt(root,gens,ctx),'receipt/provenance mismatch')
    for n in ('a','b'):
        d=root/n;a=validate_version(d/'base','base');b=validate_version(d/'mint','mint');same(diff(a,b),(root/'byte_changes.tsv').read_text(),'exact 38-byte diff');require(all((d/'base'/f'NTSC_bank{i}.sym').read_bytes()==(d/'mint'/f'NTSC_bank{i}.sym').read_bytes() for i in range(4)),'symbol addresses changed');require(all((d/'base'/f'NTSC_bank{i}.bin').read_bytes()[-64:]==(d/'mint'/f'NTSC_bank{i}.bin').read_bytes()[-64:] for i in range(4)),'tail changed');require(all(p.stat().st_size>0 for p in d.rglob('*.log')),'empty log')
    verify_processes(root,gens,ctx)
    return True

# Complete, deterministic transcripts from the authenticated independent verification
# archive and original successful CI artifact, NOT derived from the new receipt.
# Full equality detects mixed/partial output as well as a contradictory final line.
LOG_PIN={'generator':'49922cfd2de82377745791ce24b1e97145281425bf523e37fb9e53da278237fa',
         'patch':'6f5cd7456bc984d6f96a873d68a544923f60fb3b945bdbdc6936ab04a992970c',
         'assemble':'af426131f297dccd18e7c676306444eb9f89a62392886e5c4b2dd3b916759846'}

def paths(d, names):
    return {name:digest(d/name) for name in names}

def base_names():
    return [NAME['base']]+[f'bank{i}.asm' for i in range(4)]+[f'NTSC_bank{i}.{ext}' for i in range(4) for ext in ('bin','sym','lst')]

def asm_names():return [f'bank{i}.asm' for i in range(4)]

def native_names(i):return [f'NTSC_bank{i}.{ext}' for ext in ('bin','sym','lst')]

# Finite registry from authenticated, independently checked native and CI archives.
# No profile is derived from the payload being validated. Unknown hosts fail closed.
PROFILES={
 'local-3135':{
  'python_version':'3.13.5 (main, Jul 15 2026, 20:25:40) [GCC 14.2.0]',
  'python':('/opt/pyvenv/bin/python','/opt/pyvenv/bin/python','17b78e0a93175e86f9ac03141924fd7a7f0c0c52e66b34bfa0de20ffef989df1','Python 3.13.5'),
  'patch':('/usr/bin/patch','/usr/bin/patch','121ea00cd7ad3567f8a2d23370807c924f40ad4352733120cf9b150ed33e978f','GNU patch 2.8')},
 'ci-ubuntu2404-3123':{
  'python_version':'3.12.3 (main, Aug 31 2026, 10:18:26) [GCC 13.3.0]',
  'python':('/usr/bin/python3','/usr/bin/python3.12','e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f','Python 3.12.3'),
  'patch':('/usr/bin/patch','/usr/bin/patch','a7ae8b838a75711c06f86a2a8293dcad85a20b564670a120717e704c436e6f3a','GNU patch 2.7.6')}}

def elf64(data):
    # Bounded structural check for our pinned ELF64 little-endian Linux executables.
    # Not a universal ELF verifier: require regular program/section tables and
    # an executable file-backed LOAD segment containing the entry point.
    require(len(data)>=64 and data[:7]==b'\x7fELF\x02\x01\x01','ELF64 little endian header')
    et,mach,ver,entry,phoff,shoff,flags,ehsize,phsize,phnum,shsize,shnum,shstr=struct.unpack_from('<HHIQQQIHHHHHH',data,16)
    require(et in (2,3) and mach==62 and ver==1 and ehsize==64,'ELF executable x86_64 identity')
    require(phsize==56 and 0<phnum<128 and 64<=phoff<=len(data)-phsize*phnum,'ELF program table bounds')
    require(shsize==64 and 0<shnum<256 and 64<=shoff<=len(data)-shsize*shnum and 0<shstr<shnum,'ELF section table bounds')
    executable=False
    for i in range(phnum):
        kind,pflags,offset,vaddr,paddr,filesz,memsz,align=struct.unpack_from('<IIQQQQQQ',data,phoff+i*phsize)
        require(offset<=len(data) and filesz<=len(data)-offset,'ELF segment file bounds')
        if kind==1:
            require(filesz<=memsz,'ELF LOAD sizes')
            require(align in (0,1) or (align & (align-1)==0 and offset%align==vaddr%align),'ELF LOAD alignment')
            if pflags&1 and vaddr<=entry<vaddr+filesz:executable=True
    require(executable,'ELF entry point not executable')
    for i in range(shnum):
        _,kind,_,_,offset,size,_,_,_,_=struct.unpack_from('<IIQQQQIIQQ',data,shoff+i*shsize)
        if kind!=8:require(offset<=len(data) and size<=len(data)-offset,'ELF section file bounds')
    return 'ELF64-LE-x86_64'

def qualified_tools(workspace,ctx):
    w=Path(workspace);require(type(workspace) is str and w.is_absolute() and str(w)==workspace and w.name.startswith('.imint-') and '..' not in w.parts,'workspace identity')
    profile='local-3135' if ctx is None else 'ci-ubuntu2404-3123';p=PROFILES[profile]
    tools={}
    for role,vals in [('python',p['python']),('patch',p['patch']),('dasm',(str(w/'bin/dasm'),str(w/'bin/dasm'),DASM,'DASM 2.20.14.1'))]:
        path,resolved,h,version=vals
        tools[role]=dict(role=role,path=path,resolved_path=resolved,sha256=h,version=version,architecture='ELF64-LE-x86_64',probe_argv=[path] if role=='dasm' else [path,'--version'],probe_returncode=1 if role=='dasm' else 0)
    return dict(workspace=workspace,profile=profile,controlled_path=str(w/'bin')+':/usr/bin:/bin',tools=tools,python_version=p['python_version'],platform='x86_64')

def validate_tool_bytes(data,tool):
    same(elf64(data),tool['architecture'],'tool architecture');same(sha(data),tool['sha256'],'unqualified tool binary')

def tool_snapshot(stage,w,env,ctx):
    data=qualified_tools(str(w),ctx);same(platform.machine(),data['platform'],'build platform');same(sys.version,data['python_version'],'qualified Python version');same(env['PATH'],data['controlled_path'],'controlled PATH')
    (stage/'tool-evidence').mkdir()
    for role,tool in data['tools'].items():
        invocation=sys.executable if role=='python' else role
        path=shutil.which(invocation,path=env['PATH']);same(path,tool['path'],'qualified invocation path '+role)
        real=Path(path).resolve(strict=True);same(str(real),tool['resolved_path'],'qualified resolved path '+role)
        require(real.is_file() and os.access(real,os.X_OK),'tool missing');raw=real.read_bytes();validate_tool_bytes(raw,tool)
        # Execute only a live host binary AFTER checking its independent pin.
        cmd=[path] if role=='dasm' else [path,'--version']
        q=subprocess.run(cmd,cwd=w,env=env,capture_output=True,text=True,timeout=10)
        same(cmd,tool['probe_argv'],'tool probe argv '+role);same(q.returncode,tool['probe_returncode'],'tool version probe exit '+role)
        same((q.stdout+q.stderr).splitlines()[0],tool['version'],'tool version probe '+role)
        same(digest(real),tool['sha256'],'tool changed during qualification');(stage/'tool-evidence'/role).write_bytes(raw)
    write(stage/'tools.json',data);return data

def expected_operation(stage,tooldata,gens,n,operation,i=None):
    w=Path(tooldata['workspace']);tools=tooldata['tools'];d=stage/n
    if operation=='generator':
        key='python';argv=[tools[key]['path'],'-I','tools/build_rc5_e1e.py',str(w/f'native-{n}')];cwd=str(w/f'source-{n}');inputs={'source.zip':digest(stage/'source.zip'),'tree':TREE,'generator_inputs':gens,'nested_dasm_sha256':DASM};outputs=paths(d/'base',base_names());log=f'{n}/generator.log'
    elif operation=='patch':
        key='patch';argv=['patch','--batch','--forward','--fuzz=0','-p1','-i',str(w/'stage/RECOMMENDED_SOURCE.diff')];cwd=str(w/'stage'/n/'mint');inputs={'asm':paths(d/'base',asm_names()),'spec':SPEC_SHA};outputs=paths(d/'mint',asm_names());log=f'{n}/patch.log'
    else:
        require(operation=='assemble' and type(i) is int and 0<=i<4,'unknown operation');key='dasm';m=w/'stage'/n/'mint';stem=m/f'NTSC_bank{i}';argv=[tools[key]['path'],str(m/f'bank{i}.asm'),'-f3','-DTV=0',f'-o{stem}.bin',f'-l{stem}.lst',f'-s{stem}.sym'];cwd=str(m);inputs=paths(d/'mint',[f'bank{i}.asm']);outputs=paths(d/'mint',native_names(i));log=f'{n}/mint/NTSC_bank{i}.log'
    return dict(pair=n,operation=operation,bank=i,argv=argv,cwd=cwd,profile=tooldata['profile'],controlled_path=tooldata['controlled_path'],tool=tools[key],returncode=0,inputs=inputs,outputs=outputs,log=log,stdout_sha256=LOG_PIN[operation],stderr_sha256=sha(b''),log_sha256=LOG_PIN[operation])

def recorded_process(records,stage,tooldata,gens,n,operation,i,cmd,cwd,env,actual_outputs,actual_inputs,runner=subprocess.run):
    # Capture actual argv, cwd, exit status, stdout/stderr and file hashes at the
    # subprocess boundary, before any receipt or manifest is generated.
    args=list(map(str,cmd));key={'generator':'python','patch':'patch','assemble':'dasm'}[operation]
    same(env['PATH'],tooldata['controlled_path'],'actual controlled PATH');tool=tooldata['tools'][key]
    actual=shutil.which(args[0],path=env['PATH']);same(actual,tool['path'],'actual invocation path')
    executable=Path(actual).resolve(strict=True);same(str(executable),tool['resolved_path'],'actual resolved tool path');same(digest(executable),tool['sha256'],'actual tool identity')
    result=runner(args,cwd=cwd,env=env,capture_output=True,text=True,timeout=180)
    stdout=result.stdout.encode('utf-8');stderr=result.stderr.encode('utf-8')
    log=f'{n}/'+({'generator':'generator.log','patch':'patch.log'}.get(operation,f'mint/NTSC_bank{i}.log'))
    (stage/log).write_bytes(stdout+stderr)
    same(result.returncode,0,'actual process exit');same(str(Path(shutil.which(args[0],path=env['PATH'])).resolve(strict=True)),tool['resolved_path'],'tool resolution changed during execution');same(digest(executable),tool['sha256'],'tool changed during execution')
    records.append(dict(pair=n,operation=operation,bank=i,argv=args,cwd=str(cwd),profile=tooldata['profile'],controlled_path=env['PATH'],tool=tool,returncode=result.returncode,inputs=actual_inputs,outputs=actual_outputs(),log=log,stdout_sha256=sha(stdout),stderr_sha256=sha(stderr),log_sha256=sha(stdout+stderr)))
    return result

def semantic_log(stage,record):
    p=stage/record['log'];raw=p.read_bytes();op=record['operation']
    # Match the exact grammar and independently established complete transcript.
    # Do not infer success from a substring or the final line alone.
    if op=='assemble':same(raw,b'\nComplete. (0)\n','DASM complete transcript')
    elif op=='patch':same(raw,b'patching file bank1.asm\npatching file bank2.asm\n','exact two-file patch transcript')
    else:
        text=raw.decode('utf-8');prefix=''.join(f'{tv} {i} \nComplete. (0)\n\n' for tv in ('NTSC','PAL') for i in range(4))
        require(text.startswith(prefix),'nested historical native completion sequence')
        first,end=json.JSONDecoder().raw_decode(text,len(prefix))
        bridge='\n'+('\nComplete. (0)\n'*4)
        require(text[end:].startswith(bridge),'E1E native completion sequence')
        second,last=json.JSONDecoder().raw_decode(text,end+len(bridge));same(text[last:],'\n','generator transcript end')
        same(set(first),{'NTSC','PAL'},'historical build report formats');same(first['NTSC']['bytes'],16384,'historical NTSC size');same(first['NTSC']['sha256'],'37254135026e805cc74bf8e66bfb513312f929e23054eb8e00e55a7ba62c4a28','historical E1D identity')
        same(second['baseline_sha256'],first['NTSC']['sha256'],'generator report baseline');d=stage/record['pair']/'base'
        same(second['candidate_sha256'],digest(d/NAME['base']),'generator report ROM output');same(second['size'],(d/NAME['base']).stat().st_size,'generator report size')
        same([b['bank'] for b in second['banks']],list(range(4)),'generator report bank order');same([b['sha256'] for b in second['banks']],[digest(d/f'NTSC_bank{i}.bin') for i in range(4)],'generator report actual bank outputs')
        same([b['changed'] for b in second['banks']],[0,84,40,389],'historical E1D/E1E delta');same(second['total_changed'],513,'historical delta total')
    same(sha(raw),LOG_PIN[op],f"{record['pair']} {op} complete semantic transcript")

def verify_processes(stage,gens,ctx):
    td=strict(stage/'tools.json');require(type(td) is dict and 'workspace' in td,'tool evidence schema')
    expected_tools=qualified_tools(td['workspace'],ctx)
    for role,tool in expected_tools['tools'].items():
        validate_tool_bytes((stage/'tool-evidence'/role).read_bytes(),tool)
    same(td,expected_tools,'qualified tool profile, role, paths, version or PATH')
    expected=[]
    for n in ('a','b'):
        for op,i in [('generator',None),('patch',None)]+[('assemble',i) for i in range(4)]:
            record=expected_operation(stage,td,gens,n,op,i);semantic_log(stage,record);expected.append(record)
    same(strict(stage/'processes.json'),expected,'ordered typed process identity/input/output/log evidence')
    for n in ('a','b'):
        for v in ('base','mint'):
            origin=Path(td['workspace'])/(f'native-{n}' if v=='base' else f'stage/{n}/mint')
            for i in range(4):
                header=(stage/n/v/f'NTSC_bank{i}.lst').read_bytes().splitlines()[0]
                same(header,f'------- FILE {origin}/bank{i}.asm LEVEL 1 PASS {1 if i==3 else 2}'.encode(),'listing actual source location')

def build(z,dasm,out,ctx):
    host();absent(out);checkctx(ctx);require(digest(dasm)==DASM,'wrong DASM');spec=ROOT/'graphics/imint-spec/RECOMMENDED_SOURCE.diff'
    with tempfile.TemporaryDirectory(prefix='.imint-',dir=out.parent) as tmp:
        w=Path(tmp);env=environment(w,dasm);stage=w/'stage';stage.mkdir();shutil.copyfile(z,stage/'source.zip');shutil.copyfile(spec,stage/'RECOMMENDED_SOURCE.diff');shutil.copyfile(ROOT/'graphics/imint-spec/byte_changes.tsv',stage/'byte_changes.tsv')
        td=tool_snapshot(stage,w,env,ctx);records=[]
        for n in ('a','b'):
            d=stage/n;d.mkdir();src=w/('source-'+n);gens=tree(stage/'source.zip',src,env);native=w/('native-'+n);absent(native)
            recorded_process(records,stage,td,gens,n,'generator',None,[sys.executable,'-I','tools/build_rc5_e1e.py',native],src,env,lambda:paths(native,base_names()),{'source.zip':digest(stage/'source.zip'),'tree':TREE,'generator_inputs':paths(src,GENS),'nested_dasm_sha256':digest(w/'bin/dasm')})
            base=d/'base';base.mkdir()
            for name in base_names():shutil.copyfile(native/name,base/name)
            validate_version(base,'base');mint=d/'mint'
            # Keep the approved generator unchanged; observe its actual patch subprocess.
            real_run=subprocess.run
            def capture(cmd,**kwargs):
                same(set(kwargs),{'cwd','capture_output','text','check'},'patch call contract');same(kwargs['capture_output'],True,'patch capture');same(kwargs['text'],True,'patch text');same(kwargs['check'],True,'patch check')
                return recorded_process(records,stage,td,gens,n,'patch',None,cmd,kwargs['cwd'],env,lambda:paths(mint,asm_names()),{'asm':paths(mint,asm_names()),'spec':digest(stage/'RECOMMENDED_SOURCE.diff')},runner=real_run)
            with intercept('subprocess.run',side_effect=capture):generate(base,mint,stage/'RECOMMENDED_SOURCE.diff')
            banks=[]
            for i in range(4):
                stem=mint/f'NTSC_bank{i}'
                for name in native_names(i):absent(mint/name)
                recorded_process(records,stage,td,gens,n,'assemble',i,[w/'bin/dasm',mint/f'bank{i}.asm','-f3','-DTV=0',f'-o{stem}.bin',f'-l{stem}.lst',f'-s{stem}.sym'],mint,env,lambda:paths(mint,native_names(i)),paths(mint,[f'bank{i}.asm']));banks.append(stem.with_suffix('.bin').read_bytes())
            (mint/NAME['mint']).write_bytes(b''.join(banks));validate_version(mint,'mint')
        write(stage/'processes.json',records)
        write(stage/'receipt.json',receipt(stage,gens,ctx));write(stage/'manifest.json',inventory(stage));verify(stage,ctx);absent(out)
        f=ctypes.CDLL(None,use_errno=True).renameat2;f.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];f.restype=ctypes.c_int
        if f(-100,os.fsencode(stage),-100,os.fsencode(out),1):raise OSError(ctypes.get_errno(),'atomic publication rejected')
def consumer(z,ctx,runmeta,artifact,expected):
    require(type(expected) is dict and set(expected)=={'id','size_in_bytes'},'expected authenticated artifact identity');require(all(type(expected[k]) is int and expected[k]>0 for k in expected),'artifact identity types');same(artifact['id'],expected['id'],'artifact ID');same(artifact['size_in_bytes'],expected['size_in_bytes'],'artifact size metadata');same(z.stat().st_size,expected['size_in_bytes'],'artifact actual size')
    checkctx(ctx);require(ctx is not None,'missing trusted CI context');same(runmeta['id'],ctx['run_id'],'run');same(runmeta['run_attempt'],ctx['run_attempt'],'attempt');same(runmeta['head_sha'],ctx['head_sha'],'head');same(runmeta['repository']['full_name'],REPO,'repo');same(runmeta['path'].split('@')[0],WORKFLOW,'workflow');same(runmeta['status'],'completed','incomplete CI');same(runmeta['conclusion'],'success','failed CI');same(artifact['name'],f"IMINT_SEMANTIC_VALIDATED_{ctx['run_id']}_{ctx['run_attempt']}",'artifact name');same(artifact['workflow_run']['id'],ctx['run_id'],'artifact run');same(artifact['workflow_run']['head_sha'],ctx['head_sha'],'artifact head');same(artifact['expired'],False,'expired artifact');same(artifact['digest'],'sha256:'+digest(z),'artifact digest')
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)/'artifact';unpack(z,d);verify(d,ctx)
def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True);b=s.add_parser('build');b.add_argument('source',type=Path);b.add_argument('dasm',type=Path);b.add_argument('out',type=Path);v=s.add_parser('verify');v.add_argument('out',type=Path);v.add_argument('--context',type=Path);c=s.add_parser('consumer');c.add_argument('archive',type=Path);c.add_argument('context',type=Path);c.add_argument('run',type=Path);c.add_argument('artifact',type=Path);c.add_argument('expected_artifact',type=Path);a=p.parse_args();host()
    if a.cmd=='build':build(a.source.resolve(),a.dasm.resolve(),a.out.absolute(),context())
    elif a.cmd=='verify':verify(a.out,strict(a.context) if a.context else context())
    else:consumer(a.archive,strict(a.context),strict(a.run),strict(a.artifact),strict(a.expected_artifact))
    print('IMINT_NATIVE_GATE_PASS')
if __name__=='__main__':
    try:main()
    except Exception as e:print('REJECTED:',e,file=sys.stderr);sys.exit(1)
