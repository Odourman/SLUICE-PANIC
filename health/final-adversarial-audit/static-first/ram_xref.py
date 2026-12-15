#!/usr/bin/env python3
"""Textual RAM references; indexed/alias hits require manual interpretation.
Usage: python3 ram_xref.py path/to/analysis > ram_xref.tsv
No reachability, TV conditional, raw numeric or indirect target inference.
"""
import csv,re,sys,pathlib
root=pathlib.Path(sys.argv[1]); rows=list(csv.DictReader((root/'PREFLIGHT_RAM_DECLARATIONS.tsv').open(),delimiter='\t'))
variables={r['name']:r for r in rows if r['start_hex'] and r['name'] not in ('UNALLOCATED','STACK_RESERVE','ramEnd')}
pat=re.compile(r'^\s*(adc|and|asl|bit|cmp|cpx|cpy|dec|eor|inc|lda|ldx|ldy|lsr|ora|rol|ror|sbc|sta|stx|sty)\s+([^;]+)',re.I)
print('bank\tline\top\toperand\tsymbol\taccess\taddress_note\tnearest_label')
for b in range(4):
 label=''
 for n,line in enumerate((root/f'candidate/a/bank{b}.asm').read_text().splitlines(),1):
  m=re.match(r'^([A-Za-z_][\w]*):',line)
  if m: label=m.group(1)
  m=pat.match(line)
  if not m: continue
  op,arg=m.group(1).lower(),m.group(2).strip()
  if arg.startswith('#'):continue
  q=re.match(r'^\(?\s*([A-Za-z_]\w*)(?:\s*\+\s*(\d+))?',arg)
  if not q or q.group(1) not in variables: continue
  name=q.group(1); offset=int(q.group(2) or 0); row=variables[name]; addr=int(row['start_hex'],16)+offset
  access='write' if op in ('sta','stx','sty') else 'read/write' if op in ('inc','dec','asl','lsr','rol','ror') else 'read'
  note=f'${addr:02X}'+(' indexed: effective address not bounded here' if re.search(r',\s*[xXyY]',arg) else '')+(' indirect pointer' if arg.startswith('(') else '')
  print(f'{b}\t{n}\t{op}\t{arg}\t{name}\t{access}\t{note}\t{label}')
