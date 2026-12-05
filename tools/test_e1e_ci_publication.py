#!/usr/bin/env python3
"""Diagnostic-only final gate challenges using real prior successful CI intermediates.
Does not upload a ROM. The full production workflow is not fault-injected.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import e1e_ci_gate as g
import build_e1e_provenance as h


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('native','negative','reject','context','report'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();ctx=h.ci_context(h.load(a.context));results=[]
    def execute(case,mutate=None,expected='REJECT',expected_context=ctx):
        with tempfile.TemporaryDirectory(prefix='publication-diagnostic-') as tmp:
            root=Path(tmp);out=root/'final'
            for k in ('native','negative','reject'):shutil.copytree(getattr(a,k),root/k)
            if mutate:mutate(root)
            try:g.finalize(root/'native',root/'negative',root/'reject',out,expected_context)
            except (h.GateError,OSError,ValueError,TypeError,KeyError) as exc:
                actual='REJECT' if not out.exists() else 'INVALID_OUTPUT';reason=str(exc)
            else:
                g.verify_bundle(out,expected_context);actual='ACCEPT';reason='actual final validator passed'
            row=dict(case=case,expected=expected,actual=actual,output_exists=out.exists(),reason=reason);results.append(row);print(json.dumps(row),flush=True)
    def mutate_json(path,fn):
        j=h.load(path);fn(j);h.write(path,j)
    def manifest(root):h.write(root/'manifest.json',h.inventory(root))
    def flip(path):
        b=bytearray(path.read_bytes());b[0]^=1;path.write_bytes(b)
    def bad_provenance(root):
        d=root/'native'/'a';mutate_json(d/'receipt.json',lambda j:j.pop('source_zip_sha256'));manifest(d)
        # Recompute native marker manifest claim, so failure is semantic not a stale marker.
        mutate_json(root/'native'/'native.json',lambda j:j['manifest_sha256'].update(a=h.digest(d/'manifest.json')))
    def bad_report(root):
        d=root/'native'/'a';h.write(d/'E'/'diff.json',{});manifest(d)
        mutate_json(root/'native'/'native.json',lambda j:j['manifest_sha256'].update(a=h.digest(d/'manifest.json')))
    execute('actual_valid_intermediates',expected='ACCEPT')
    execute('corrupt_native_bank',lambda r:flip(r/'native'/'a'/'E'/'NTSC_bank2.bin'))
    execute('missing_native_intermediate',lambda r:shutil.rmtree(r/'native'))
    execute('invalid_manifest',lambda r:h.write(r/'native'/'a'/'manifest.json',{}))
    execute('invalid_provenance_rehashed',bad_provenance)
    execute('invalid_semantic_report_rehashed',bad_report)
    execute('invalid_native_marker',lambda r:mutate_json(r/'native'/'native.json',lambda j:j.update(status='FAIL')))
    execute('invalid_regression_marker',lambda r:mutate_json(r/'negative'/'regression-marker.json',lambda j:j.update(status='FAIL')))
    execute('missing_reject_marker',lambda r:(r/'reject'/'reject-marker.json').unlink())
    execute('invalid_reject_result',lambda r:mutate_json(r/'reject'/'probe.json',lambda j:j.update(returncode=0)))
    execute('wrong_expected_attempt',expected_context={**ctx,'run_attempt':str(int(ctx['run_attempt'])+1)})
    execute('missing_regression_intermediate',lambda r:shutil.rmtree(r/'negative'))
    h.write(a.report,results)
    h.require(all(x['actual']==x['expected'] for x in results),'publication regression failed')
    print(f'PASS {len(results)} actual final-validator challenge cases; diagnostic only')

if __name__=='__main__':main()
