#!/usr/bin/env python3
import json
from gopher_hud import expected
rows=[json.loads(line) for line in open('work/closure/gopher_hud.jsonl')]
r=next(x for x in rows if x['mode']==1 and x['score']==123456)
assert r['glyph20']!=expected(213456)
print('HUD_MUTATED_DIGIT_ORDER_EXPECTATION_REJECTED')
