#!/usr/bin/env python3
"""Diagnostic only; use a valid delivery and exact unmodified wrapper. No product changes."""
import argparse, importlib.util, json, shutil, tempfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("wrapper",type=Path)
p.add_argument("valid",type=Path)
a=p.parse_args()
spec=importlib.util.spec_from_file_location("h",a.wrapper.resolve())
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
h.verify(a.valid)
with tempfile.TemporaryDirectory() as t:
    s=Path(t)/"stage";shutil.copytree(a.valid,s)
    q=s/"receipt.json";j=json.loads(q.read_text())
    for k in ["python","git","source_zip_sha256","generator_inputs_sha256","commands","infrastructure_commit_ci","ci_run_id"]:
        j.pop(k)
    q.write_text(json.dumps(j))
    (s/"manifest.json").write_text(json.dumps(h.inventory(s)))
    # On reviewed commit this returns successfully; corrected implementation must reject.
    h.verify(s)
    out=Path(t)/"DIAGNOSTIC_ONLY"
    h.publish(s,out)
    h.verify(out)
    print("MAIN-BUILD-001 REPRODUCED: invalid provenance accepted in disposable directory")
