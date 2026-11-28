import pathlib,sys,gzip,hashlib,json,struct,collections
from stella_libretro import Core
root=pathlib.Path(__file__).resolve().parent.parent;source=pathlib.Path(sys.argv[2]);out=pathlib.Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True);n=int(sys.argv[4]);c=Core(sys.argv[1],str(root/'SLUICE_PANIC_RC5_E1_NTSC.bin'),out,0);expected=gzip.decompress((source/'states.bin.gz').read_bytes());n=min(n,len(expected)//130);mismatch=[];pixels=hashlib.sha256();ramhash=hashlib.sha256();inputhash=hashlib.sha256();neg=False
for f in range(n):
 record=expected[f*130:(f+1)*130];mask=struct.unpack('<H',record[:2])[0];keys={k for k in range(16) if mask&(1<<k)};c.run(keys,f);r=c.memory();pixels.update(c.pixels);ramhash.update(r);inputhash.update(record[:2]);
 if r!=record[2:] and len(mismatch)<20:mismatch.append([f,r.hex(),record[2:].hex()])
 if f==1000:
  mutated=bytes([record[2]^1])+record[3:];neg=r!=mutated
 if f in (0,8,1000):c.snapshot(f)
c.close();result=dict(info=c.info,source=source.name,callbacks=n,ram_mismatches=mismatch,ram_sha256=ramhash.hexdigest(),pixel_sha256=pixels.hexdigest(),input_sha256=inputhash.hexdigest(),negative_expected_byte_mutation_detected=neg);(out/'result.json').write_text(json.dumps(result,indent=2));print(result,flush=True)
