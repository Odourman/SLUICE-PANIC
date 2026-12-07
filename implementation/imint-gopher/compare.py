import json,hashlib,pathlib,collections
P=pathlib.Path('evidence')
def require(x,msg):
 if not x:raise RuntimeError(msg)
def read(p):return [json.loads(x) for x in p.read_text().splitlines()]
a,b,c=[read(p) for p in (P/'base.jsonl',P/'mint.jsonl',pathlib.Path('reference/e.jsonl'))]
require(len(a)==len(b)==len(c)==6000,'callback count')
new={'schedule_hash','audio_register_schedule','reserved_writes'}
require(all({k:v for k,v in x.items() if k not in new}==z for x,z in zip(a,c)),'baseline instrumentation qualification mismatch')
def norm(r):
 d={k:v for k,v in r.items() if k not in {'video','bus_hash','instruction_hash','ram'}}
 m=bytearray.fromhex(r['ram']);m[46]=m[78]=0;d['ram']=m.hex();return d
require(all(norm(x)==norm(y) for x,y in zip(a,b)),'candidate gameplay/timing/audio differential mismatch')
require((P/'base.audio.raw').read_bytes()==(P/'mint.audio.raw').read_bytes()==pathlib.Path('reference/e.audio.raw').read_bytes(),'raw Gopher audio mismatch')
for rs in (a,b):
 require(collections.Counter(x['raster'] for x in rs)=={39:1,262:5999},'raster length')
 require(all(x['reserved_writes']==0 for x in rs[1:]) and rs[0]['reserved_writes']==13,'RAM startup/gameplay')
 require(min(x['minsp'] for x in rs)==247,'stack')
 require({x['variant'] for x in rs if x['mode']==1}=={0,1},'both modes')
diff=collections.Counter()
for x,y in zip(a,b):
 diff.update(hex(128+i) for i,(u,v) in enumerate(zip(bytes.fromhex(x['ram']),bytes.fromhex(y['ram']))) if u!=v)
summary={'result':'GOPHER_CONTROLLER_PASS','rows':len(b),'baseline_qualification':len(a),'full_262_intervals':5999,'boot_partial':39,'schedule_and_audio_register_matches':6000,'PCM_signal_sha256':hashlib.sha256((P/'mint.audio.raw').read_bytes()).hexdigest(),'audio_bytes':(P/'mint.audio.raw').stat().st_size,'RAM_diff':dict(diff),'boot_reserved_writes':b[0]['reserved_writes'],'gameplay_reserved_writes':sum(x['reserved_writes'] for x in b[1:]),'stack_min':min(x['minsp'] for x in b),'modes':dict(collections.Counter((x['mode'] for x in b))),'variants':dict(collections.Counter(x['variant'] for x in b if x['mode']==1)),'max_level':max(x['level'] for x in b),'bus_accesses':sum(x['bus_count'] for x in b),'video_differing_callbacks':sum(x['video']!=y['video'] for x,y in zip(a,b))}
(P/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
