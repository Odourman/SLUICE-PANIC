"""Document source-derived nominal balance parameters; actual emulator fixtures are separate."""
import csv,pathlib
OUT=pathlib.Path(__file__).parent
variants=('E1E','FLOW_OPT','CLASSIC_ONRAMP','EXPERT_SPEED','EXPERT_GAP','LATE_RAMP')
with (OUT/'parameter_map.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['rom','mode','level','natural_level','base_speed','phase_extra_mean','mean_pixels_per_tick','nominal_warning_seconds','global_gap_ticks_phase0','phase1','phase2','phase3','active_lanes','retire_delay_min','retire_delay_max','initial_delay_ticks','move_repeat_frames','mandatory_per_level','score_cap','level_cap'])
 for v in variants:
  for m in (0,1):
   for l in range(1,256):
    if m==0:
     base=1 if l<11 else 2
     b=([0,0,0,0,0,2,2,4,4,6,6,0,0,2,2,3][min(l,15)] if v=='E1E' or (v=='LATE_RAMP' and l<48) else 4 if v=='LATE_RAMP' else [0,0,0,0,0,1,2,3,4,5,6,0,1,2,2][l] if l<15 else 3 if l<32 else 4 if l<96 else 5)/8
     g=[24,24,24,24,24,24,22,22,20,20,18,18,16,16,14,14][l] if l<16 else 12 if v in ('E1E','LATE_RAMP') or l<32 else 11 if l<64 else 10
     if v=='CLASSIC_ONRAMP' and l in range(2,10):g={2:28,3:28,4:28,5:26,6:24,7:24,8:22,9:22}[l]
     gaps=[g]*4
    else:
     base=1 if l<7 else 2
     b=0 if l<4 or 7<=l<9 else .5 if l<7 else .25 if l<13 else .375 if v=='E1E' or l<24 or (v=='LATE_RAMP' and l<32) else .5 if l<48 or (v=='LATE_RAMP' and l<96) else .625 if v=='LATE_RAMP' else .625 if l<80 or v=='EXPERT_SPEED' else .75
     gaps=[12]*4 if l<7 else [10,16,10,14] if l<13 else [8,12,16,10] if v in ('E1E','LATE_RAMP') or l<24 else [9,12,10,14] if l<48 or v=='EXPERT_GAP' else [8,11,10,12] if l<80 else [8,9,10,11]
    w.writerow([v,'Expert' if m else 'Classic',l,int(not m or l>=7),base,b,base+b,round(104/(50*(base+b)),4),*gaps,4 if m else min(4,l+1),15 if l<8 else 10,46 if l<8 else 25,'8/40/72/104',10,8,999999,255])
