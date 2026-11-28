"""Bounded audit of retained exact E1 traces, excluding A2R control and boot traces."""
import pathlib,gzip,collections,json,re,numpy as np
root=pathlib.Path(__file__).resolve().parent.parent;DT=np.dtype([('cy','<u8'),('pc','<u2'),('addr','<u2'),('flags','<u2'),('line','<u2'),('clock','<u2'),('bank','u1'),('w','u1'),('val','u1'),('a','u1'),('x','u1'),('y','u1'),('sp','u1')]);counts=collections.Counter();sites=collections.Counter();owners=collections.Counter();hist=collections.Counter();issues=[];res=[];ramwrite=[];tia=collections.Counter();branch_cross=[]
for p in sorted((root/'raw').rglob('*.bus.gz')):
 if any(part in ('negative','witness_a2r') for part in p.parts):continue
 # Do not assess first boot partial trace as a stable frame.
 if p.parent.name=='input_edges' and int(re.search(r'(\d+)\.bus',p.name).group(1))<4:continue
 z=np.frombuffer(gzip.decompress(p.read_bytes()),dtype=DT);a=z['addr']&0x1fff;w=z['w']==1;ram=(a&0x1280)==0x80;al=ram&((a&127)>=40)&((a&127)<=45);wr=ram&w;direct=wr&(a<0x100);counts['files']+=1;counts['bus_accesses']+=len(z);counts['alias_semantic_reads']+=int((al&~w&(z['flags']==8)).sum());counts['alias_writes']+=int((al&w).sum());counts['reserved_mirror_writes']+=int((wr&((a&127)>=91)&((a&127)<=103)).sum());counts['direct_stack_reserve_writes']+=int((direct&((a&127)>=104)).sum());counts['stack_mirror_writes']+=int((wr&(a>=0x100)&((a&127)>=104)).sum());hot=int(((a>=0x1ff6)&(a<=0x1ff9)).sum());hist[hot]+=1
 mask=al&((z['flags']==8)|w);previous=None;seen=set();nread=0;nwrite=0;lastidx=-1
 # Track phase using bank and program counter for every access, not just alias events.
 for i,q in enumerate(z):
  b=int(q['bank']);pc=int(q['pc']);owner=('hud' if b==2 else 'best' if b==1 and 0xf784<=pc<0xf900 else 'text' if b==1 and 0xf600<=pc<0xf784 else 'lane' if b==1 else 'other')
  # Common F6 stub within bank1 must not erase prior lane owner before any alias access; real bank/role changes invalidate.
  if owner!=previous:seen=set();previous=owner
  if not mask[i]:continue
  idx=int(a[i]&127);site=f'b{b}:{pc:04x}:{idx+128:02x}:{"W" if w[i] else "R"}';sites[site]+=1
  if w[i]:seen.add(idx);nwrite+=1
  else:
   nread+=1;owners[owner]+=1
   if idx not in seen:issues.append([str(p.relative_to(root)),i,owner,site,int(q['val'])])
 for q in z[w&((a&0x1280)==0)&((a&63)>=0x15)&((a&63)<=0x1a)]:tia[f'{int(q["addr"]&63):02x}']+=1
 res.append([str(p.relative_to(root)),len(z),nread,nwrite,hot,int(z['sp'].min())]);
(root/'analysis').mkdir(exist_ok=True);(root/'analysis'/'bus_audit.json').write_text(json.dumps(dict(counts=dict(counts),alias_reads_by_owner=dict(owners),alias_sites=dict(sites),alias_read_before_local_write_candidates=issues,hotspot_hist=dict(hist),audio_writes=dict(tia),files=res,limits='per retained callback trace, owner boundaries inferred from exact E1 symbols; no global or all-path proof'),indent=2));print(dict(counts),owners,hist,'alias read warnings',len(issues),issues[:6])
