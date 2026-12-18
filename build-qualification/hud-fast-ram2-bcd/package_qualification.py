#!/usr/bin/env python3
"""Packaging only. Execute qualification gates first on verified inputs."""
import hashlib,json,shutil,sys,zipfile
from pathlib import Path
w=Path(sys.argv[1]).resolve(); d=w/'evidence'; out=d/'delivery';out.mkdir(exist_ok=True)
b=w/'repo/build-qualification/hud-fast-ram2-bcd'
name='FISH_SLUICE_BUILD_QUALIFICATION_I_COMPLETE.zip'
p=out/name;rom=d/'native/a/rom.bin'; standalone=out/'FISH_SLUICE_HUD_FAST_RAM2_BCD_NTSC.bin'
def hashpath(x,method='sha256'):
 with x.open('rb') as f:return hashlib.file_digest(f,method).hexdigest()
assert hashpath(rom)=='3e2975caca2072e95bf54273e43fc25ccfc3def402e64e6a417090bd7d83ce0c'
for run in ('native','native-repeat'):
 for pair in ('a','b'):assert (d/run/pair/'rom.bin').read_bytes()==rom.read_bytes()
s=json.loads((d/'qualification-tests.json').read_text());assert s['passed']==s['total']==35
assert 'SMOKE_PASS' in (d/'smoke-final2.log').read_text().splitlines()
shutil.copy2(rom,standalone)
files={
  standalone.name:standalone,
  'source/build_hud_fast_ram2_bcd.py':w/'repo/tools/build_hud_fast_ram2_bcd.py',
}
for src in ('build_imint_lane.py','build_imint.py'):
 files['source/legacy/'+src]=w/'repo/tools'/src
for src in ('HUD_FAST.diff','RAM2.diff','BCD_FAST.diff','QUALIFICATION_REPORT.md','REPRODUCTION.md','qualification_tests.py','restore_qualified_tools.sh','x11_host_compat.sh','package_qualification.py'):
 files['build-path/'+src]=b/src
for f in sorted(d.iterdir()):
 if f.is_file() and f.suffix in ('.log','.json','.sha256'):
  files['logs/'+f.name]=f
for root in ('native','native-repeat','smoke-final2'):
 for f in (d/root).rglob('*'):
  if f.is_file() and f.relative_to(d/root).parts[0] != 'home':
   files[str(f.relative_to(d))]=f
archive_tmp=p.with_suffix('.partial')
manifest=''.join(hashpath(f)+'  '+n+'\n' for n,f in sorted(files.items()))
with zipfile.ZipFile(archive_tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for n,f in sorted(files.items()):z.write(f,n)
 z.writestr('SHA256SUMS.txt',manifest)
with zipfile.ZipFile(archive_tmp) as z:
 assert z.testzip() is None
 for line in z.read('SHA256SUMS.txt').decode().splitlines():
  sha,n=line.split('  ',1)
  with z.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha,n
archive_tmp.replace(p)
print(f'{p.stat().st_size} bytes, CRC PASS, {len(files)}/{len(files)} SHA256 PASS {hashpath(p)}')
parts=w/'host/publish';parts.mkdir(exist_ok=True)
m={'archive':name,'sha256':hashpath(p),'bytes':p.stat().st_size,'manifest_entries':len(files),'parts':[]}
with p.open('rb') as f:
 for i in range(999):
  by=f.read(600000)
  if not by:break
  q=parts/(name+f'.part{i:02d}')
  q.write_bytes(by)
  m['parts'].append({'name':q.name,'bytes':len(by),'sha256':hashlib.sha256(by).hexdigest(),'blob':hashlib.sha1(b'blob '+str(len(by)).encode()+b'\0'+by).hexdigest()})
(parts/'PARTS_MANIFEST.json').write_text(json.dumps(m,indent=2)+'\n')
