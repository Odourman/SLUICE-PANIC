import json,gzip,numpy as np,pathlib
OUT=pathlib.Path(__file__).parent;root=OUT/'agents';rows=[]
for p in sorted(root.glob('LATE_RAMP_*/states.bin.gz')):
 q=root/p.parent.name.replace('LATE_RAMP','E1E',1)/'states.bin.gz'
 if not q.exists():continue
 a=np.frombuffer(gzip.decompress(p.read_bytes()),np.uint8).reshape(-1,130);b=np.frombuffer(gzip.decompress(q.read_bytes()),np.uint8).reshape(-1,130);mode=int(p.parent.name.split('_')[2]);threshold=32 if mode else 48; hits=np.where((b[:,2]==1)&(b[:,7]>=threshold))[0];stop=min(len(a),len(b),int(hits[0]) if len(hits) else len(b));eq=np.all(a[:stop,:93]==b[:stop,:93],axis=1);rows.append({'trial':p.parent.name,'threshold':threshold,'compared':stop,'match':int(eq.sum()),'first_mismatch':int(np.where(~eq)[0][0]) if not np.all(eq) else None,'full_before_threshold':bool(np.all(eq))})
r={'comparisons':len(rows),'callbacks':sum(x['compared'] for x in rows),'matching':sum(x['match'] for x in rows),'rows':rows};(OUT/'early_equivalence.json').write_text(json.dumps(r,indent=2));print(r);assert all(x['full_before_threshold'] for x in rows)
