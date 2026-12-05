#!/usr/bin/env python3
"""Global CI publication evidence. Trust context/run metadata obtained independently
from GitHub, not data in a delivery. Never publish a commercial release.
"""
import argparse
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
import build_e1e_provenance as h


def current_context():
    h.require(os.environ.get('GITHUB_ACTIONS')=='true','not actual CI environment')
    return h.ci_context(dict(repository=os.environ['GITHUB_REPOSITORY'],workflow=os.environ['GITHUB_WORKFLOW_REF'].split('@')[0].removeprefix(h.REPO+'/'),head_sha=os.environ['GITHUB_SHA'],run_id=os.environ['GITHUB_RUN_ID'],run_attempt=os.environ['GITHUB_RUN_ATTEMPT']))


def files(root, expected):
    h.require(root.is_dir() and not root.is_symlink(),'missing or symlinked intermediate root')
    h.same(sorted(x.name for x in root.iterdir()),sorted(expected),'intermediate root inventory')
    h.require(all(not p.is_symlink() for p in root.iterdir()),'intermediate symlink')


def native_record(root, ctx):
    for n in ('a','b'):h.verify(root/n,ctx)
    for v in ('D','E'):
        h.same(h.read_version(root/'a'/v,v),h.read_version(root/'b'/v,v),'two native builds')
    return dict(schema='fish-sluice.native.v1',context=ctx,status='NATIVE_PASS_UNVALIDATED',manifest_sha256={n:h.digest(root/n/'manifest.json') for n in ('a','b')})


def mark_native(root,ctx):
    files(root,['a','b']);h.write(root/'native.json',native_record(root,ctx))


def check_native(root,ctx):
    files(root,['a','b','native.json']);record=native_record(root,ctx);h.same(h.load(root/'native.json'),record,'native marker');return record


LEGACY_CASES = set('python_O python_OO python_optimize_env existing_output wrong_source_tree wrong_tool_identity wrong_source_version missing_bank truncated_bank oversized_bank swapped_banks wrong_bank_order_in_rom one_rom_byte wrong_expected_hash_receipt wrong_baseline outside_allowed_diff wrong_vector missing_generated_asm corrupt_symbol corrupt_listing manifest_missing_entry corrupt_manifest_bound_log extra_unlisted_payload failed_generator failed_native_dasm partial_successful_generator interrupted_actual_build concurrent_publish_collision'.split())
# Pinned test population, not a threshold that can be met by duplicate tests.
REGRESSION_CASES = set('MAIN-BUILD-001 missing_python missing_git missing_source_zip_sha256 missing_generator_inputs_sha256 missing_commands missing_infrastructure_commit_ci missing_ci_run_id invalid_python invalid_git invalid_source_zip_sha256 invalid_generator_inputs_sha256 invalid_commands invalid_infrastructure_commit_ci invalid_ci_run_id invalid_dasm_version invalid_result ci_local_contradiction receipt_optimize_false receipt_optimize_float pinned_rom_claim_wrong pinned_dasm_claim_wrong corrupt_receipt_without_remanifest corrupt_diff_json_rehashed corrupt_bank_report_rehashed empty_build_logs_rehashed empty_extra_directory flip_E/FISH_SLUICE_RC5_E1E_NTSC.bin flip_E/NTSC_bank2.bin flip_E/bank1.asm flip_E/NTSC_bank2.sym flip_E/NTSC_bank1.lst flip_E/NTSC.sym flip_E/SLUICE_PANIC_NTSC.bin swapped_bank_files missing_bank extra_payload manifest_missing_entry O OO env_opt isolated_env_opt existing_output dangling_output wrong_version bad_zip source_bytes source_exec_mode source_path_traversal source_duplicate source_symlink wrong_dasm_binary full_build_race verify_root_symlink verify_payload_symlink actual_kill extra_receipt_key duplicate_receipt_key wrong_schema wrong_ci_attempt combined_MAIN diff_count_wrong diff_removed_symbol_wrong diff_bool_count bank_end_wrong bank_order_wrong truncated_log process_exit_wrong process_argv_wrong process_bool_exit process_outputs_wrong source_archive_wrong source_tree_wrong_rehashed probe_version_wrong probe_dasm_empty MAIN_publish same_tree_repack trusted_ci_mismatch valid_positive'.split())


def regression_record(root,native,ctx):
    raw=(root/'legacy.log').read_text();i=raw.find('{\n  "negative_controls"');h.require(i>=0,'legacy report missing')
    legacy=h.strict_json(raw[i:]);h.keys(legacy,['negative_controls','results'],'legacy report');h.same(legacy['negative_controls'],28,'legacy count');h.require(type(legacy['results']) is list and len(legacy['results'])==28,'legacy list')
    for x in legacy['results']:
        h.keys(x,['case','status','reason'],'legacy result');h.same(x['status'],'PASS_REJECTED','legacy result');h.require(type(x['reason']) is str and bool(x['reason']),'legacy reason')
    h.same(sorted(x['case'] for x in legacy['results']),sorted(LEGACY_CASES),'legacy test population')
    reg=h.load(root/'regression.json');h.require(type(reg) is list,'regression list')
    for x in reg:
        h.keys(x,['case','expected','actual','reason'],'regression result');expected={'empty_extra_directory':'ACCEPT','same_tree_repack':'ACCEPT','valid_positive':'ACCEPT','full_build_race':'ONE_ACCEPT','actual_kill':'NO_PUBLISH'}.get(x['case'],'REJECT');h.same(x['expected'],expected,'regression expected');h.same(x['actual'],expected,'regression actual');h.require(type(x['reason']) is str and bool(x['reason']),'regression reason')
    h.same(sorted(x['case'] for x in reg),sorted(REGRESSION_CASES),'regression population')
    lines=(root/'regression.log').read_text().splitlines();h.require(lines and lines[-1]==f'TOTAL {len(reg)} unexpected []','regression log status')
    # Bind the actual report rows printed by the laboratory to its JSON result.
    printed=[h.strict_json(s) for s in lines if s.startswith('{"case":')];h.same(printed,reg,'regression stdout rows')
    return dict(schema='fish-sluice.regression.v1',context=ctx,status='REGRESSION_PASS',native_manifest_sha256=native['manifest_sha256'],legacy_count=28,regression_count=len(reg),log_sha256={n:h.digest(root/n) for n in ('legacy.log','regression.json','regression.log')})


def mark_regression(root,native_root,ctx):
    files(root,['legacy.log','regression.json','regression.log']);native=check_native(native_root,ctx);h.write(root/'regression-marker.json',regression_record(root,native,ctx))


def check_regression(root,native,ctx):
    files(root,['legacy.log','regression.json','regression.log','regression-marker.json']);record=regression_record(root,native,ctx);h.same(h.load(root/'regression-marker.json'),record,'regression marker')


def reject_record(root,ctx):
    log=(root/'rejection.log').read_text();h.same(log.strip(),'REJECTED: optimized Python/PYTHONOPTIMIZE forbidden','reject probe stdout')
    evidence=h.load(root/'probe.json');h.same(evidence,{'returncode':1,'output_exists':False},'reject probe actual status')
    return dict(schema='fish-sluice.reject.v1',context=ctx,status='REJECT_PROBE_PASS',log_sha256=h.digest(root/'rejection.log'),probe_sha256=h.digest(root/'probe.json'))


def run_reject(root,ctx):
    root.mkdir();out=root.parent/'forbidden-probe-output';h.absent(out)
    cmd=[sys.executable,'-O',str(Path(h.__file__).resolve()),'build','--dzip',str(root/'no-D.zip'),'--ezip',str(root/'no-E.zip'),'--dasm',str(root/'no-dasm'),'--output',str(out)]
    proc=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
    (root/'rejection.log').write_text(proc.stdout+proc.stderr);h.write(root/'probe.json',{'returncode':proc.returncode,'output_exists':os.path.lexists(out)});h.write(root/'reject-marker.json',reject_record(root,ctx))


def check_reject(root,ctx):
    files(root,['rejection.log','probe.json','reject-marker.json']);h.same(h.load(root/'reject-marker.json'),reject_record(root,ctx),'reject marker')


def final_record(root,ctx):
    native=check_native(root/'native',ctx);check_regression(root/'negative',native,ctx);check_reject(root/'reject',ctx)
    return dict(schema='fish-sluice.final-ci.v1',status='ALL_REQUIRED_GATES_PASS_NOT_RELEASE',context=ctx,native_marker_sha256=h.digest(root/'native'/'native.json'),regression_marker_sha256=h.digest(root/'negative'/'regression-marker.json'),reject_marker_sha256=h.digest(root/'reject'/'reject-marker.json'))


def final_inventory(root):
    h.require(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in root.rglob('*')),'nonregular final item')
    return {p.relative_to(root).as_posix():h.digest(p) for p in sorted(root.rglob('*')) if p.is_file() and p!=root/'bundle_manifest.json'}


def verify_bundle(root,ctx):
    files(root,['native','negative','reject','final.json','bundle_manifest.json']);h.same(h.load(root/'final.json'),final_record(root,ctx),'final marker');h.same(h.load(root/'bundle_manifest.json'),final_inventory(root),'final manifest')


def finalize(native,negative,reject,output,ctx):
    h.absent(output);h.require(output.parent.is_dir(),'final output parent')
    # All three independently delivered artifacts must validate, with the same externally supplied context.
    check_regression(negative,check_native(native,ctx),ctx);check_reject(reject,ctx)
    with tempfile.TemporaryDirectory(prefix='.ci-final-unvalidated-',dir=output.parent) as tmp:
        root=Path(tmp)/'bundle';root.mkdir()
        for path,name in ((native,'native'),(negative,'negative'),(reject,'reject')):shutil.copytree(path,root/name,symlinks=True)
        h.write(root/'final.json',final_record(root,ctx));h.write(root/'bundle_manifest.json',final_inventory(root));verify_bundle(root,ctx)
        # Same trusted-parent, atomic no-clobber semantics as local build.
        import ctypes
        libc=ctypes.CDLL(None,use_errno=True);fn=libc.renameat2;fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
        if fn(-100,os.fsencode(root),-100,os.fsencode(output),1)!=0:raise OSError(ctypes.get_errno(),'final atomic no-replace failed')


def verify_consumer(archive,ctx,run_meta,artifact_meta):
    """Use authenticated GitHub API readbacks fetched separately by the consumer.
    Local JSON files are not signatures. A successful current attempt is required.
    """
    h.same(run_meta['id'],int(ctx['run_id']),'run id');h.same(run_meta['run_attempt'],int(ctx['run_attempt']),'run attempt');h.same(run_meta['head_sha'],ctx['head_sha'],'run head');h.same(run_meta['repository']['full_name'],ctx['repository'],'run repository');h.same(run_meta['path'].split('@')[0],ctx['workflow'],'run workflow');h.same(run_meta['status'],'completed','run status');h.same(run_meta['conclusion'],'success','run conclusion')
    h.same(artifact_meta['name'],f"E1E_FINAL_VALIDATED_NTSC_LAB_{ctx['run_id']}_{ctx['run_attempt']}",'artifact name');h.same(artifact_meta['workflow_run']['id'],int(ctx['run_id']),'artifact run');h.same(artifact_meta['workflow_run']['head_sha'],ctx['head_sha'],'artifact head');h.same(artifact_meta['expired'],False,'artifact expiration');h.same(artifact_meta['digest'],'sha256:'+h.digest(archive),'artifact digest')
    with tempfile.TemporaryDirectory(prefix='e1e-consumer-') as tmp:
        root=Path(tmp)
        with zipfile.ZipFile(archive) as z:
            h.require(z.testzip() is None,'artifact CRC');seen=set()
            for i in z.infolist():
                p=PurePosixPath(i.filename);h.require(p.parts and not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename,'unsafe artifact path');h.require(p not in seen,'duplicate artifact path');seen.add(p)
                if i.is_dir():continue
                h.require(stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),'nonregular artifact entry');dest=root.joinpath(*p.parts);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(i))
        verify_bundle(root,ctx)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    def add(name,*args):
        p=sub.add_parser(name)
        for a in args:p.add_argument(a,type=Path)
        return p
    add('context','output')
    for name,args in [('mark-native',('root',)),('check-native',('root',)),('mark-regression',('root','native')),('reject-probe',('root',)),('finalize',('native','negative','reject','output')),('verify-bundle',('root',)),('verify-consumer',('archive','run_meta','artifact_meta'))]:
        p=add(name,*args);p.add_argument('--ci-context',type=Path,required=True)
    a=parser.parse_args()
    try:
        h.interpreter()
        if a.command=='context':h.write(a.output,current_context())
        else:
            ctx=h.ci_context(h.load(a.ci_context));h.require(ctx is not None,'expected CI context required')
            if a.command=='mark-native':mark_native(a.root,ctx)
            elif a.command=='check-native':check_native(a.root,ctx)
            elif a.command=='mark-regression':mark_regression(a.root,a.native,ctx)
            elif a.command=='reject-probe':run_reject(a.root,ctx)
            elif a.command=='finalize':finalize(a.native,a.negative,a.reject,a.output,ctx)
            elif a.command=='verify-bundle':verify_bundle(a.root,ctx)
            elif a.command=='verify-consumer':verify_consumer(a.archive,ctx,h.load(a.run_meta),h.load(a.artifact_meta))
        print('PASS: '+a.command);return 0
    except (h.GateError,OSError,ValueError,TypeError,KeyError,AttributeError,zipfile.BadZipFile,subprocess.SubprocessError) as exc:
        print('REJECTED: '+str(exc),file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
