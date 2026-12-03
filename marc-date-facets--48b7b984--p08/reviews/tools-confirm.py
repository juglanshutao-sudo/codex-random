"""Certify point and span witnesses against explicit enumerated Gregorian dates."""
import calendar,csv,json,subprocess as sp,sys,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
snap=Path(sys.argv[1]).resolve()
ns='{http://www.loc.gov/MARC21/slim}'
models={'leap':('e19uu0229',[y for y in range(1900,2000) if calendar.isleap(y)]),
        'sparse':('s19u5    ',list(range(1905,2000,10))),
        'question':('q19631966',list(range(1963,1967))),
        'span':('i196u197u',[(a,b) for a in range(1960,1970) for b in range(1970,1980)])}
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);source=t/'independent.xml';coll=ET.Element(ns+'collection')
 for id,(code,_) in models.items():
  r=ET.SubElement(coll,ns+'record')
  for tag,field in [('001',id),('008','240101'+code+25*' ')]:
   ET.SubElement(r,ns+'controlfield',tag=tag).text=field
 ET.ElementTree(coll).write(source)
 trials=0
 for lo,hi in [(1900,1900),(1904,1904),(1971,1971),(1972,1972),(1900,1999),(1960,1969),(1969,1970),(2000,2005),(1901,1903)]:
  out=t/f'{lo}-{hi}'
  sp.run([sys.executable,'-B',snap/'facets.py',source,'--start',str(lo),'--end',str(hi),'--unknown','exclude','--out',out],check=True,capture_output=True)
  selected={r['id'] for r in json.loads((out/'selected.json').read_text())}
  rows=list(csv.DictReader((out/'facets.csv').open()))
  for row in rows:
   key=row['id'];values=set(models[key][1]);interval=key=='span'
   def match(v):return v[0]<=hi and v[1]>=lo if interval else lo<=v<=hi
   inside={v for v in values if match(v)};outside=values-inside
   expect='possible' if inside and outside else 'hit' if inside else 'miss'
   assert row['verdict']==expect and (key in selected)==bool(inside)
   for field,allowed in [('overlap_example',inside),('disjoint_example',outside)]:
    raw=row[field]
    assert bool(raw)==bool(allowed)
    if raw:assert (tuple(map(int,raw.split('..'))) if interval else int(raw)) in allowed
   if not interval:assert int(row['compatible_year_count'])==len(values)
   trials+=1
 print(trials,'record × window combinations, explicit sets of both witness types and actual selection: PASS')
