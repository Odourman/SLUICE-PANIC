import json,struct,hashlib,collections,pathlib
P=pathlib.Path('evidence')
def rows(p):return [json.loads(x) for x in p.read_text().splitlines()]
a,b,c=rows(P/'mint.jsonl'),rows(P/'lane.jsonl'),rows(pathlib.Path('reference/mint.jsonl'))
assert len(a)==len(b)==600 and len(c)==6000
new={'timed_audio','timed_tia','timed_hotspots'}
assert all(x['ram']==z['ram'] and x['raster']==z['raster'] for x,z in zip(a[:240],c[:240],strict=True))
ignore={'bus_hash','instruction_hash','bus_count','instruction_count','dummy','schedule_hash','audio_register_schedule','timed_tia'}
diff=collections.Counter()
for x,y in zip(a,b,strict=True):
 diff.update(k for k in x if x[k]!=y[k])
 assert {k:v for k,v in x.items() if k not in ignore}=={k:v for k,v in y.items() if k not in ignore},(x['frame'],[k for k in x if k not in ignore and x[k]!=y[k]])
assert (P/'mint.audio.raw').read_bytes()==(P/'lane.audio.raw').read_bytes()
for x in (a,b):
 assert collections.Counter(r['raster'] for r in x)=={39:1,262:599},collections.Counter(r['raster'] for r in x)
 assert x[0]['reserved_writes']==13 and sum(r['reserved_writes'] for r in x[1:])==0 and min(r['minsp'] for r in x)==247
fmt='<IIIiHHBB';r=[list(struct.iter_unpack(fmt,(P/(n+'.audio.raw.tia')).read_bytes())) for n in ('mint','lane')]
assert len(r[0])==len(r[1])
sh=collections.Counter();wrap=0;vals=collections.Counter();forced=0
for x,y in zip(*r,strict=True):
 assert x[:2]==y[:2] and x[4:]==y[4:],(x,y)
 delta=(y[2]-x[2])*228+y[3]-x[3]
 assert delta in (0,-9),(x,y,delta)
 if delta:
  assert x[7]==1 and 0xf29c<=x[4]<=0xf2c7,(x,y)
  sh[(x[5]&63,x[3],y[3])]+=1;wrap+=x[2]!=y[2];forced+=x[0]>=240;vals[x[5]&63]+=1
summary={'result':'TARGETED_BOUNDARY_PASS','prefix_RAM_raster_reference_rows':240,'revision_profile':'LatePFx + LateColor + LateVDELGRP0 + LateVDELGRP1','new_forced_callbacks':360,'new_forced_fixtures':120,'rows':len(a),'raster':dict(collections.Counter(x['raster'] for x in a)),'audio_bytes':(P/'mint.audio.raw').stat().st_size,'audio_sha256':hashlib.sha256((P/'mint.audio.raw').read_bytes()).hexdigest(),'selected_tia':len(r[0]),'shifts':sum(sh.values()),'forced_shifts':forced,'wraps':wrap,'register_counts':dict(vals),'clock_pairs':[[*k,v] for k,v in sorted(sh.items())],'changed_fields':dict(diff)}
(P/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
