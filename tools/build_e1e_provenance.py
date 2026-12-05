#!/usr/bin/env python3
"""Corrected E1E NTSC provenance build wrapper; legacy generators remain untouched.
Linux amd64, Python >=3.10, Git and exact shared-kit DASM. No release authority.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

COMMITS = {'D': '8d148ba71b1b0721105506314d11e62ed9c4ce01', 'E': 'fa385d6e0305617c3cde27898a1934daf0b956a3'}
TREES = {'D': '75e95be152227b01601218b2dd8ae51d1b74ba25', 'E': '5b3da97dffdba6ed0f574ac967e8c88b17ca27fe'}
ROM = {'D': '37254135026e805cc74bf8e66bfb513312f929e23054eb8e00e55a7ba62c4a28', 'E': '8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b'}
BANK = {
    'D': ['01f3f118b751313bbd79dc1bfcb9de0d5020f1337b6b8a8b1d4b5ca21de4e924', '0ed85d30b14746964e641321b216a589265a6cfc839cfedcddd38200754027a0', '4b1c13960614d1ed80eff86d9fa7ec69e945208e3da6d1588829085674fb6d3a', 'f8968e2f1df2ed4d5c6049f0ae10819588b3582f75384a925562a47dd576076e'],
    'E': ['01f3f118b751313bbd79dc1bfcb9de0d5020f1337b6b8a8b1d4b5ca21de4e924', '6675c8e632cf88ee77570884f8e9c0d878d83ea1ab2f88bc73abe59eb27a128e', 'fe2dbc920178a221ff1de05513e68a7d25d01b66eac19d593734dff6058cf2b1', '6af5badcc9beb5286a3a279c72dc62a830879cdb93ac77c112cc9b9464d88fd7']}
ASM_SYM = {'D': '9b72cfc74d12b0724389b75ac3ec5bdc1a9932a2622894c419addedbb36c9d7a', 'E': 'd7e1f3908348b6d159ef6adbbd2c2aa555bbb1a6a76dd3778b392836e3a9ec0e'}
LISTING = {'D': '1051964ef8d071bcd78fa9fe11fd5a469ee6a53df525ac3add70acfdaf1d81a5', 'E': '126e6e1157d128d7691af371c1a66d96ad08d2df58ce25417cb51b22fbfac3bd'}
DASM = 'cfb23732297a4fe1c8d4a78d44206037d97733aedb2772503bbf029a4aa91291'
KIT = 'b33c322b4671e0b8343373d859f60b34105e1941a2d64c29c8a41dd44e36794b'
RANGES = [[], [(0x52a, 0x545), (0x55e, 0x565), (0x950, 0x982)], [(0x2bf, 0x2e7)], [(0, 0x185)]]
NAMES = {'D': 'SLUICE_PANIC_NTSC.bin', 'E': 'FISH_SLUICE_RC5_E1E_NTSC.bin'}

class GateError(RuntimeError):
    pass

def require(ok: bool, message: str) -> None:
    if not ok:
        raise GateError(message)

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def digest(path: Path) -> str:
    return sha(path.read_bytes())

def interpreter() -> None:
    require(sys.flags.optimize == 0 and __debug__ and not os.environ.get('PYTHONOPTIMIZE'), 'optimized Python/PYTHONOPTIMIZE forbidden')
    require(sys.version_info >= (3, 10) and sys.platform == 'linux' and platform.machine() == 'x86_64', 'unsupported host')

def absent(path: Path) -> None:
    require(not os.path.lexists(path), 'output exists: ' + str(path))

def run(cmd, cwd: Path, env: dict, log: Path | None = None) -> str:
    result = subprocess.run([str(x) for x in cmd], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180, text=True, errors='replace')
    if log is not None:
        log.write_text(result.stdout)
    require(result.returncode == 0, f'child exit {result.returncode}: {cmd[0]}\n{result.stdout[-3000:]}')
    return result.stdout.strip()

def extract(archive: Path, dest: Path, version: str, env: dict) -> None:
    dest.mkdir()
    seen = set()
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None, 'source ZIP CRC')
        for entry in z.infolist():
            name = PurePosixPath(entry.filename)
            require(not name.is_absolute() and '..' not in name.parts and '.git' not in name.parts and '\\' not in entry.filename and name.parts, 'unsafe ZIP path')
            if entry.is_dir():
                continue
            mode = entry.external_attr >> 16
            require(stat.S_IFMT(mode) in (0, stat.S_IFREG) and name not in seen, 'nonregular/duplicate ZIP entry')
            seen.add(name)
            target = dest.joinpath(*name.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(entry))
            target.chmod(0o755 if mode & 0o111 else 0o644)
    run(['git', 'init', '-q'], dest, env)
    run(['git', '-c', 'core.filemode=true', '-c', 'core.autocrlf=false', 'add', '-f', '.'], dest, env)
    tree = run(['git', 'write-tree'], dest, env)
    require(tree == TREES[version], f'{version} source tree mismatch: {tree}')

def tool(path: Path) -> None:
    require(path.is_file() and digest(path) == DASM and os.access(path, os.X_OK), 'DASM identity/executable mismatch')

def normalized_listing(path: Path) -> bytes:
    return re.sub(rb'(?m)^(------- FILE ).*?(/bank[0-3]\.asm LEVEL )', rb'\1ROOT\2', path.read_bytes())

def read_version(root: Path, version: str) -> list[bytes]:
    rom = (root / NAMES[version]).read_bytes()
    require(len(rom) == 16384 and sha(rom) == ROM[version], version + ' full ROM identity')
    banks = [(root / f'NTSC_bank{i}.bin').read_bytes() for i in range(4)]
    require(all(len(b) == 4096 for b in banks), version + ' bank size')
    require([sha(b) for b in banks] == BANK[version] and b''.join(banks) == rom, version + ' bank identity/order')
    require(all(b[-6:] == b'\xc0\xff' * 3 and b[0xfc0:] == banks[0][0xfc0:] for b in banks), version + ' F6 stub/vectors')
    require((root / 'SLUICE_PANIC_NTSC.bin').read_bytes() == rom, version + ' historical alias')
    generated = [root / f'bank{i}.asm' for i in range(4)] + [root / f'NTSC_bank{i}.sym' for i in range(4)]
    require(sha(b''.join(p.read_bytes() for p in generated)) == ASM_SYM[version], version + ' generated ASM/symbol identity')
    require(sha(b''.join(normalized_listing(root / f'NTSC_bank{i}.lst') for i in range(4))) == LISTING[version], version + ' listing identity')
    return banks

def identity(d: Path, e: Path) -> None:
    old, new = read_version(d, 'D'), read_version(e, 'E')
    for i, (a, b) in enumerate(zip(old, new)):
        diff = {j for j, (x, y) in enumerate(zip(a, b)) if x != y}
        allowed = {j for lo, hi in RANGES[i] for j in range(lo, hi)}
        require(diff == allowed and all(b[j] == 255 for j in diff) and a[0xfc0:] == b[0xfc0:], f'bank {i} exact FF-only diff/stub')

def inventory(root: Path) -> dict:
    items = sorted(root.rglob('*'))
    require(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in items), 'nonregular delivery item')
    return {p.relative_to(root).as_posix(): digest(p) for p in items if p.is_file() and p != root / 'manifest.json'}

# Fixed independently accepted generator identities, from pinned Git trees.
COMMON = {
    'graphics/V1/asm/graphics_data.inc': 'bcc35def81d90de3792907f8f5777487eb837e6ac6706e75d1d1e8c33dce1afa',
    'src/main.asm': '2f3e90160ec7bec6bdd4f3f4962d35004b2979b211e8cf0fd2babb554d1cd8d4',
    'tools/build_rc2.py': '3c5efb4dfe90a2470b4f80ab17d17b84098b00e849ac133c1511b91a333e0048',
    'tools/build_rc5_a1.py': 'c527e9647335ff8358835a14fa75a8687df1c5dc150392561600c3c34eaba636',
    'tools/build_rc5_e1d.py': '34b6e6083515482ede757cb33346568ccba969d0d1f58102272c9468f906adf4'}
GENERATORS = {'D': COMMON, 'E': {**COMMON, 'tools/build_rc5_e1e.py': '59653ab234ab33433fbfdb9903e8cbdcfde8cfda45a0ddbe2fcdb294597bd29c'}}
GEN = {'D':'tools/build_rc5_e1d.py','E':'tools/build_rc5_e1e.py'}
REPO = 'Odourman/SLUICE-PANIC'
WORKFLOW = '.github/workflows/health-e1e-provenance.yml'
SCHEMA = 'fish-sluice.build-receipt.v2'
RESULT = 'all mandatory local gates passed; not product promotion'
COMMANDS = [f'python -I {GEN[v]} <fresh {v}>' for v in ('D','E')]
# Historical PAL report fields are fixed build-only evidence, not PAL runtime certification.
PAL_ROM = '5bc344db2e24789e7f65731c6feb4ac16a8964b58004fa92493c2a7a9fd9428b'
PAL_BANK = ['ce7ce8ebbea0938688d92f99a952704ff813f836526a82ec2988587d947034a3','82ae1a2962fe3fd56a25b59130fc42e7dded69fffdd18f8df3a46a588d0d8a28','26745a0ebcb1637f50210ed2835716921f8fd2659dd3078270267ed17fc9ba4b','e18604337c8a7c5d2c18507f9517371b0086fa0633e7ca80affdb5ec9f5fb015']

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON key: '+key)
        result[key] = value
    return result

def strict_json(text):
    def invalid(value): raise GateError('nonfinite JSON value: '+value)
    return json.loads(text, object_pairs_hook=unique_pairs, parse_constant=invalid)

def load(path): return strict_json(path.read_text())

def write(path, obj): path.write_text(json.dumps(obj, indent=2, sort_keys=True)+'\n')

def same(a,b,label):
    require(type(a) is type(b), label+' type')
    if isinstance(b,dict):
        require(set(a)==set(b),label+' missing/extra keys')
        for k in b: same(a[k],b[k],label+'.'+k)
    elif isinstance(b,list):
        require(len(a)==len(b),label+' length')
        for i,(x,y) in enumerate(zip(a,b)): same(x,y,label+f'[{i}]')
    else: require(a==b,label+' value')

def pattern(value, regex, label):
    require(type(value) is str and bool(re.fullmatch(regex,value)),label+' format/type')

def keys(obj, names, label):
    require(type(obj) is dict and set(obj)==set(names),label+' missing/extra keys')

def ci_context(context):
    if context is None: return None
    keys(context, ['repository','workflow','head_sha','run_id','run_attempt'], 'expected CI')
    same(context['repository'],REPO,'CI repository');same(context['workflow'],WORKFLOW,'CI workflow')
    pattern(context['head_sha'],r'[0-9a-f]{40}','CI head')
    for k in ('run_id','run_attempt'): pattern(context[k],r'[1-9][0-9]*','CI '+k)
    return context

def environment(work):
    home=work/'home';home.mkdir(exist_ok=True)
    return {'PATH':str(work/'bin')+':/usr/bin:/bin','HOME':str(home),'LC_ALL':'C.UTF-8','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','PYTHONHASHSEED':'0'}

def source_evidence(root):
    result={}
    with tempfile.TemporaryDirectory(prefix='e1e-source-check-') as tmp:
        work=Path(tmp);env=environment(work)
        for v in ('D','E'):
            archive=root/f'source-{v}.zip';source=work/v
            extract(archive,source,v,env)
            result[v]={name:digest(source/name) for name in GENERATORS[v]}
            same(result[v],GENERATORS[v],v+' generator pin')
    return result

def symbols(path):
    return {n:int(v,16) for n,v in re.findall(r'^\s*(\w+)\s+([0-9a-fA-F]{4})\b',path.read_text(),re.M)}

def reports(root):
    d,e=root/'D',root/'E';old,new=read_version(d,'D'),read_version(e,'E')
    db=[];eb=[]
    for i,(a,b) in enumerate(zip(old,new)):
        ds,es=(symbols(p/f'NTSC_bank{i}.sym') for p in (d,e))
        end=ds['BankUsedEnd'];require(0xf000<=end<=0xffc0,'bank end')
        db.append(dict(bank=i,end=hex(end),span_before_stub=end-0xf000,tail_free=0xffc0-end,sha256=sha(a)))
        changed=[j for j,(x,y) in enumerate(zip(a,b)) if x!=y]
        eb.append(dict(bank=i,sha256=sha(b),changed=len(changed),ranges=[[0xf000+lo,0xf000+hi] for lo,hi in RANGES[i]],removed_symbols={k:v for k,v in ds.items() if k not in es}))
    ntsc=dict(bytes=16384,sha256=sha(b''.join(old)),banks=db)
    pal=dict(bytes=16384,sha256=PAL_ROM,banks=[{**entry,'sha256':PAL_BANK[i]} for i,entry in enumerate(db)])
    dr={'NTSC':ntsc,'PAL':pal}
    er=dict(baseline_sha256=sha(b''.join(old)),candidate_sha256=sha(b''.join(new)),size=16384,banks=eb,total_changed=sum(x['changed'] for x in eb))
    same(load(d/'bank_report.json'),dr,'D bank report')
    same(load(e/'diff.json'),er,'E diff report')
    # The legacy generators print the report and actual native completion records.
    # Require exact parsed report objects and only the documented completion sequence.
    for v in ('D','E'):
        log=(root/f'{v}-build.log').read_text()
        require(log.count('Complete. (0)')==(8 if v=='D' else 12),v+' build log completion count')
        start=log.find('{');require(start>=0,v+' missing build log report')
        decoder=json.JSONDecoder(object_pairs_hook=unique_pairs)
        obj,stop=decoder.raw_decode(log[start:]);same(obj,dr,v+' embedded D report')
        prefix=log[:start];suffix=log[start+stop:]
        expected=''.join(f'{tv} {i} \nComplete. (0)\n\n' for tv in ('NTSC','PAL') for i in range(4))
        same(prefix,expected,v+' native log prefix')
        if v=='D': require(not suffix.strip(),'D unexpected log tail')
        else:
            j=suffix.find('{');require(j>=0,'E missing embedded diff')
            same(suffix[:j].split(),['Complete.','(0)']*4,'E native log suffix')
            obj,stop=decoder.raw_decode(suffix[j:]);same(obj,er,'E embedded diff');require(not suffix[j+stop:].strip(),'E unexpected log tail')
    for i in range(4):
        require((d/f'NTSC_bank{i}.log').read_text().strip()=='Complete. (0)', 'D per-bank native log')

def expected_files():
    result={'D-build.log','E-build.log','receipt.json','D/bank_report.json','E/diff.json','E/FISH_SLUICE_RC5_E1E_NTSC.bin','source-D.zip','source-E.zip','processes.json','python-probe.log','git-version.log','dasm-version.log'}
    for v in ('D','E'):
        result.update({v+'/SLUICE_PANIC_NTSC.bin',v+'/NTSC.sym'})
        result.update(v+f'/bank{i}.asm' for i in range(4))
        result.update(v+f'/NTSC_bank{i}.{ext}' for i in range(4) for ext in ('bin','sym','lst'))
    result.update(f'D/NTSC_bank{i}.log' for i in range(4))
    return result

def output_hashes(root,v):
    return {p.relative_to(root).as_posix():digest(p) for p in sorted((root/v).iterdir()) if p.is_file()}

def fixed_receipt(context):
    c=ci_context(context)
    return {'schema':SCHEMA,'status':'VALIDATED_NTSC_BUILD','rom':ROM,'trees':TREES,'commits':COMMITS,'dasm_sha256':DASM,'dasm_version':'2.20.14.1 (pinned binary)','bank_sha256':BANK,'asm_symbols_sha256':ASM_SYM,'normalized_listings_sha256':LISTING,'diff_counts':[0,84,40,389],'approved_kit_sha256':KIT,'optimize':0,'wrapper_sha256':digest(Path(__file__)),'commands':COMMANDS,'generator_inputs_sha256':GENERATORS,'result':RESULT,'build_environment':'ci' if c else 'local','local_infrastructure_identity':None if c else 'wrapper SHA-256; local source snapshot, no authenticated commit','infrastructure_commit_ci':c['head_sha'] if c else None,'ci_run_id':c['run_id'] if c else None,'ci_run_attempt':c['run_attempt'] if c else None,'ci_repository':c['repository'] if c else None,'ci_workflow':c['workflow'] if c else None,'pal_scope':'historical build report only; no PAL runtime acceptance'}

def verify(root: Path, context=None) -> None:
    interpreter();require(not root.is_symlink() and root.is_dir(),'delivery root must be real directory')
    files=inventory(root);same(sorted(files),sorted(expected_files()),'delivery inventory')
    same(load(root/'manifest.json'),files,'manifest/inventory')
    identity(root/'D',root/'E')
    for v in ('D','E'): require((root/v/'NTSC.sym').read_bytes()==(root/v/'NTSC_bank0.sym').read_bytes(),v+' symbol alias identity')
    r=load(root/'receipt.json');fixed=fixed_receipt(context)
    keys(r,[*fixed,'python','git','source_zip_sha256','processes_sha256'],'receipt schema')
    for k,v in fixed.items():same(r[k],v,'receipt.'+k)
    pattern(r['python'],r'3\.(?:1[0-9]|[2-9][0-9])\.\d+[^\r\n]*','receipt Python')
    pattern(r['git'],r'git version \d+\.\d+(?:\.\d+)*(?:[.\w+-]+)?','receipt Git')
    same(r['source_zip_sha256'],[digest(root/f'source-{v}.zip') for v in ('D','E')],'source archive SHA')
    same(r['processes_sha256'],digest(root/'processes.json'),'process evidence SHA')
    source_evidence(root);reports(root)
    p=load(root/'processes.json');keys(p,['schema','python','git','dasm','builds'],'process evidence')
    same(p['schema'],'fish-sluice.process.v1','process schema');same(p['git'],r['git'],'Git evidence')
    keys(p['python'],['version','executable','optimize','isolated','debug','returncode'],'Python process')
    same(p['python']['version'],r['python'],'Python version');same(p['python']['optimize'],0,'Python optimize');same(p['python']['isolated'],1,'Python isolated');same(p['python']['debug'],True,'Python debug');same(p['python']['returncode'],0,'Python returncode')
    pattern(p['python']['executable'],r'/[^\r\n]+','Python executable')
    same(p['dasm'],{'sha256':DASM,'version':'DASM 2.20.14.1','usage_returncode':1},'DASM evidence')
    same(load(root/'python-probe.log'),{k:v for k,v in p['python'].items() if k!='returncode'},'Python probe output')
    same((root/'git-version.log').read_text().strip(),r['git'],'Git probe output')
    dasm_log=(root/'dasm-version.log').read_text();require(dasm_log.startswith('DASM 2.20.14.1\n') and 'Usage: dasm sourcefile [options]' in dasm_log,'DASM version probe output')
    keys(p['builds'],['D','E'],'process builds')
    for v in ('D','E'):
        b=p['builds'][v];keys(b,['argv','cwd','destination','returncode','stdout_sha256','outputs'],'build process '+v)
        pattern(b['cwd'],r'/[^\r\n]+/source'+v,'build cwd');pattern(b['destination'],r'/[^\r\n]+/native'+v,'build destination')
        same(str(Path(b['cwd']).parent),str(Path(b['destination']).parent),'private build root')
        same(b['argv'],[p['python']['executable'],'-I',GEN[v],b['destination']],'actual argv')
        same(b['returncode'],0,'generator returncode');same(b['stdout_sha256'],digest(root/f'{v}-build.log'),'build stdout SHA');same(b['outputs'],output_hashes(root,v),'build output identities')

def publish(stage: Path, output: Path, context=None) -> None:
    verify(stage,context);absent(output)
    libc=ctypes.CDLL(None,use_errno=True);fn=libc.renameat2
    fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
    if fn(-100,os.fsencode(stage),-100,os.fsencode(output),1)!=0:raise OSError(ctypes.get_errno(),'atomic no-replace publish failed')

def build(dzip: Path,ezip: Path,dasm: Path,output: Path,context=None) -> None:
    interpreter();ci_context(context);absent(output);tool(dasm);require(output.parent.is_dir(),'output parent must exist')
    if os.environ.get('GITHUB_ACTIONS')=='true':
        require(context is not None,'CI must provide trusted expected context')
        same(context,{'repository':os.environ.get('GITHUB_REPOSITORY'),'workflow':os.environ.get('GITHUB_WORKFLOW_REF','').split('@')[0].removeprefix(REPO+'/'),'head_sha':os.environ.get('GITHUB_SHA'),'run_id':os.environ.get('GITHUB_RUN_ID'),'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT')},'actual CI environment')
    else:require(context is None,'CI provenance cannot be minted by local build')
    with tempfile.TemporaryDirectory(prefix='.e1e-unvalidated-',dir=output.parent) as tmp:
        work=Path(tmp);(work/'bin').mkdir();executable=work/'bin'/'dasm';shutil.copy2(dasm,executable);tool(executable);env=environment(work)
        stage=work/'validated';stage.mkdir();processes={'schema':'fish-sluice.process.v1','git':run(['git','--version'],work,env,stage/'git-version.log'),'dasm':{'sha256':digest(executable),'version':'DASM 2.20.14.1','usage_returncode':1},'builds':{}}
        probe_dasm=subprocess.run([str(executable)],cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10,text=True)
        (stage/'dasm-version.log').write_text(probe_dasm.stdout);require(probe_dasm.returncode==1 and probe_dasm.stdout.startswith('DASM 2.20.14.1\n'),'DASM usage/version probe')
        probe=run([sys.executable,'-I','-c','import json,sys; print(json.dumps(dict(version=sys.version,executable=sys.executable,optimize=sys.flags.optimize,isolated=sys.flags.isolated,debug=__debug__)))'],work,env,stage/'python-probe.log')
        processes['python']={**strict_json(probe),'returncode':0}
        require(processes['python']['optimize']==0 and processes['python']['debug'] is True,'child Python assertion mode')
        for v,archive in (('D',dzip),('E',ezip)):
            source=work/('source'+v);snapshot=stage/f'source-{v}.zip';shutil.copyfile(archive,snapshot);extract(snapshot,source,v,env)
            same({name:digest(source/name) for name in GENERATORS[v]},GENERATORS[v],v+' generator pin')
            dest=work/('native'+v);argv=[sys.executable,'-I',GEN[v],str(dest)]
            run(argv,source,env,stage/f'{v}-build.log');read_version(dest,v);copy=stage/v;copy.mkdir()
            for path in sorted(dest.iterdir()):
                if path.is_file() and (path.name.startswith(('NTSC','bank','diff')) or path.name in NAMES.values()):shutil.copy2(path,copy/path.name)
            processes['builds'][v]={'argv':argv,'cwd':str(source),'destination':str(dest),'returncode':0,'stdout_sha256':digest(stage/f'{v}-build.log'),'outputs':output_hashes(stage,v)}
        read_version(work/'nativeE_baseline','D');identity(stage/'D',stage/'E');tool(executable)
        write(stage/'processes.json',processes)
        receipt={**fixed_receipt(context),'python':processes['python']['version'],'git':processes['git'],'source_zip_sha256':[digest(stage/f'source-{v}.zip') for v in ('D','E')],'processes_sha256':digest(stage/'processes.json')}
        write(stage/'receipt.json',receipt);write(stage/'manifest.json',inventory(stage));publish(stage,output,context)

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build')
    for name in ('dzip','ezip','dasm','output'):b.add_argument('--'+name,type=Path,required=True)
    v=sub.add_parser('verify');v.add_argument('output',type=Path)
    for p in (b,v):p.add_argument('--ci-context',type=Path)
    args=parser.parse_args()
    try:
        interpreter();context=ci_context(load(args.ci_context)) if args.ci_context else None
        if args.command=='build':build(args.dzip.resolve(),args.ezip.resolve(),args.dasm.resolve(),args.output.absolute(),context)
        else:verify(args.output,context)
        print('VALIDATED_NTSC_BUILD: exact E1D/E1E identity and provenance; no product promotion');return 0
    except (GateError,OSError,ValueError,KeyError,TypeError,AttributeError,zipfile.BadZipFile,subprocess.SubprocessError) as exc:
        print('REJECTED: '+str(exc),file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
