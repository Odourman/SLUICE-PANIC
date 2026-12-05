import json,gzip,collections,hashlib,pathlib,itertools
import numpy as np
from PIL import Image,ImageDraw
root=pathlib.Path(__file__).parent;prior=root.parent/'prior';res={};windows=[]
for p in sorted((root/'windows').glob('*/E1E/result.json')):
 e=json.loads(p.read_text());d=json.loads((p.parent.parent/'E1D/result.json').read_text());ee=gzip.decompress((p.parent/'rows.json.gz').read_bytes());dd=gzip.decompress((p.parent.parent/'E1D/rows.json.gz').read_bytes());windows.append(dict(profile=e['profile'],traced=e['traced'],prefix=e['prefix_callbacks'],matched=e['matched_prior_91'],intervals=e['raster'],bus=e['bus_events'],minsp=e['min_sp'],removed=e['removed'],free=e['free'],row_equal=ee==dd,pcm_equal=e['full_pcm_sha256']==d['full_pcm_sha256'],bank_sequences=e['bank_sequences'],pollmax=e['pollmax']))
res['windows']=windows
res['natural_summary']={k:sum(x[k] for x in windows) for k in ('traced','prefix','matched','bus','removed','free')};res['natural_summary']['full_intervals']=sum(x['intervals'].get('19912',0) for x in windows)
a=root/'audio_animation';e=json.loads((a/'E1E/result.json').read_text());d=json.loads((a/'E1D/result.json').read_text());res['audio_animation']=dict(priority_cases=len(e['priority_cases']),priority_failures=len(e['priority_failures']),callbacks=e['callbacks'],raster=e['raster'],bus=e['bus_events'],removed=e['removed'],pcm=e['pcm'],lifecycle=e['lifecycle'],row_equal=gzip.decompress((a/'E1E/rows.json.gz').read_bytes())==gzip.decompress((a/'E1D/rows.json.gz').read_bytes()),pcm_equal=(a/'E1E/tia_audio.wav').read_bytes()==(a/'E1D/tia_audio.wav').read_bytes(),original_oracle_failures=len(json.loads((a/'E1E_oracle_v1/result.json').read_text())['priority_failures']))
# Actual frame-by-frame colored impact shapes. One-frame presentation lag at judgement; no claim same frame as logical verdict.
anim=[]
for p in sorted((a/'E1E').glob('*.npz')):
 mode,lane,typ=p.stem.split('_',2);lane=int(lane);z=np.load(p);rgb=z['rgb'];state=z['state'];b=rgb[:,48+40*lane:70+40*lane,106:135];red=np.all(b==[210,81,80],axis=3);yellow=np.all(b==[253,253,72],axis=3);black=np.all(b==0,axis=3);m=red if typ=='fish_closed' else yellow;counts=m.sum((1,2));active=np.where(counts>0)[0];shapes=len({x.tobytes() for x in m if x.any()});rr=dict(tag=p.stem,frames=len(rgb),red_counts=red.sum((1,2)).tolist(),yellow_counts=yellow.sum((1,2)).tolist(),black_counts=black.sum((1,2)).tolist(),visible_colored_frames=len(active),first=int(active[0]) if len(active) else None,last=int(active[-1]) if len(active) else None,distinct_colored_masks=shapes)
 if typ=='fish_closed':
  # The red gate flash outlasts the sprite; isolate red pixels outside the residual gate mask.
  minmask=min((x for x in red if x.any()),key=lambda x:x.sum());sprite=red&~minmask[None];nshape=len({x.tobytes() for x in sprite if x.any()});on=np.where(sprite.any((1,2)))[0];rr['red_sprite_masks']=nshape;rr['red_sprite_visible_frames']=len(on);rr['red_gate_only_pixels']=int(minmask.sum());rr['pixel_oracle']=nshape==1 and len(on)>0 and on[0]==1 and not yellow.any()
 elif typ=='bomb_closed':rr['pixel_oracle']=shapes==5 and len(active)>0 and active[0]==1 and not red.any()
 elif typ=='bomb_open':rr['pixel_oracle']=len(active)>0 and active[0]>=3 and active[0]<=5 and not red.any() and all(black[i].sum()>0 for i in range(3))
 elif typ=='terminal':rr['pixel_oracle']=sum(state[:,3]>0)==96
 else:rr['pixel_oracle']=None
 anim.append(rr)
res['animation_pixel']=anim
# Source-based logical phases vs presentation: table references retained in prior source. Actual six fish colors/phase masks in training; compare body left 6 pixels and tail variations per actual forced fixture.
tr=json.loads((root/'visual/templates.json').read_text());body=[]
for col,lv in itertools.product(range(6),(4,8,12,16)):
 rows=[(x[1],np.array(x[4],dtype=bool)) for x in tr if x[0]=='fish' and x[2]==col and x[3]==lv];
 # right-align shapes because tail may vary left edge; compare six stable front columns, from actual native silhouettes.
 front=[m[:,-6:] for _,m in rows];body.append(dict(color=col,level=lv,phase_masks=len({m.tobytes() for _,m in rows}),front6_stable=all(np.array_equal(front[0],x) for x in front[1:])))
res['fish_body']=body
# Crop exact lower title prompt band from actual prior native screenshot (not a new emulator capture).
im=np.array(Image.open(prior/'raw/visual_e1e/text_m0_v0_s0.png').convert('RGB'));mask=im[156:176].min(2)>160;crop=[];sheet=Image.new('RGB',(480,488),(18,18,18));dr=ImageDraw.Draw(sheet)
for i,n in enumerate((0,2,4,6,8,12)):
 b=im.copy();
 if n:b[:,:n]=0;b[:,-n:]=0
 lost=int(mask[:,:n].sum()+mask[:,-n:].sum()) if n else 0;crop.append(dict(each_side=n,pixels_lost=lost,percent=round(100*lost/mask.sum(),2),total=int(mask.sum())));x=i%3*160;y=i//3*244;sheet.paste(Image.fromarray(b),(x,y));dr.text((x+3,y+228),f'{n}px each; {lost} px lost',fill='white')
sheet.save(root/'visual/title_crop_corrected.png');res['title_crop_corrected']=crop
# Preserve original wrong crop band analysis and explicitly distinguish it. Blue contrast per old exact fixture data, supplement actual luma contrast in new templates.
old=json.loads((prior/'raw/visual_e1e/pixels.json').read_text());blue=sorted([x for x in old if x['kind']==1 and x['pos']==60 and x['lane']==0],key=lambda x:x['mean_luma'])[:8];res['prior_contrast_min_cases']=blue
# Oracle negative via corrupted copy of a measured register row (not ROM or new emulator run).
case=next(x for x in e['priority_cases'] if x.get('event')==6 and x['old']==0);orig=dict(case['writes']);mut=orig.copy();mut[24]^=1;res['audio_oracle_negative']={'recorded_frequency':orig[24],'corrupted_frequency':mut[24],'expected':8,'original_pass':orig[24]==8,'mutant_detected':mut[24]!=8,'scope':'offline altered recorded row; no modified ROM'}
# Visual metrics separated by natural/forced.
records=json.loads((root/'visual/records.json').read_text());cms=collections.defaultdict(collections.Counter)
for x in records:cms[x['tag'].split(':')[0]][x['true']+'->'+x['pred']['label']]+=1
res['visual_native_by_population']={k:dict(v) for k,v in cms.items()};res['visual']=json.loads((root/'visual/result.json').read_text());
(root/'SUMMARY.json').write_text(json.dumps(res,indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else str(x)));print('windows',res['natural_summary'],[x['row_equal'] for x in windows]);print('pixel checks',collections.Counter((x['tag'].split('_',2)[2],x['pixel_oracle']) for x in anim));print('body',collections.Counter((x['phase_masks'],x['front6_stable']) for x in body));print('crop',crop);print('neg',res['audio_oracle_negative'])
