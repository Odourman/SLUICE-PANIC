import json,hashlib,pathlib,collections,struct
P=pathlib.Path('evidence')
def require(x,msg):
 if not x:raise RuntimeError(msg)
def read(p):return [json.loads(x) for x in p.read_text().splitlines()]
a,b,c=[read(p) for p in (P/'mint.jsonl',P/'lane.jsonl',pathlib.Path('reference/mint.jsonl'))]
require(len(a)==len(b)==len(c)==6000,'callback count')
new={'timed_audio','timed_tia','timed_hotspots'}
require(all({k:v for k,v in x.items() if k not in new}==z for x,z in zip(a,c)),'baseline instrumentation qualification mismatch')
require((P/'mint.audio.raw').read_bytes()==pathlib.Path('reference/mint.audio.raw').read_bytes(),'baseline audio qualification')
ignore={'bus_hash','instruction_hash','bus_count','instruction_count','dummy','schedule_hash','audio_register_schedule','timed_tia'}
differences=collections.Counter()
for x,y in zip(a,b):
 differences.update(k for k in x if x[k]!=y[k])
 require({k:v for k,v in x.items() if k not in ignore}=={k:v for k,v in y.items() if k not in ignore},f'candidate differential frame {x["frame"]} fields {[k for k in x if x[k]!=y[k] and k not in ignore]}')
require((P/'mint.audio.raw').read_bytes()==(P/'lane.audio.raw').read_bytes(),'raw Gopher audio mismatch')
for rs in (a,b):
 require(collections.Counter(x['raster'] for x in rs)=={39:1,262:5999},'raster length')
 require(all(x['reserved_writes']==0 for x in rs[1:]) and rs[0]['reserved_writes']==13,'RAM startup/gameplay')
 require(min(x['minsp'] for x in rs)==247,'stack')
 require({x['variant'] for x in rs if x['mode']==1}=={0,1},'both modes')
fmt='<IIIiHHBB';r=[list(struct.iter_unpack(fmt,(P/(n+'.audio.raw.tia')).read_bytes())) for n in ('mint','lane')]
require(len(r[0])==len(r[1]),'selected TIA counts')
shifts=collections.Counter();unexpected=[]
for x,y in zip(*r):
 # PC, register, value and bank remain; WSYNC value need not matter but exact here.
 if x[:3]!=y[:3] or x[4:]!=y[4:]:unexpected.append([x,y]);continue
 delta=y[3]-x[3]
 if delta: shifts[(hex(x[4]),hex(x[5]),delta)]+=1
 require(delta in (0,-9),f'unexpected TIA shift {x} {y}')
 if delta:require(x[7]==1 and 0xf29c<=x[4]<=0xf2c7,'shift outside lane setup')
require(not unexpected,'unexpected TIA event sequence')
summary={'result':'GOPHER_CONTROLLER_PASS_BOUNDED','rows':len(b),'baseline_qualification':len(a),'full_262_intervals':5999,'boot_partial':39,'timed_audio_hotspots_RAM_video_matches':6000,'audio_bytes':(P/'lane.audio.raw').stat().st_size,'raw_audio_sha256':hashlib.sha256((P/'lane.audio.raw').read_bytes()).hexdigest(),'fields_differing_callbacks':dict(differences),'selected_tia_events':len(r[0]),'selected_tia_shifts':[list(k)+[v] for k,v in sorted(shifts.items())],'stack_min':min(x['minsp'] for x in b),'bus_accesses':[sum(x['bus_count'] for x in rs) for rs in (a,b)]}
(P/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
