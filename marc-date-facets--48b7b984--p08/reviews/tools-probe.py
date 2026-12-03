"""Read back CSV, selections and raw MARC evidence for reference and adversarial cases."""
import csv,json,subprocess as sp,sys,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from pymarc import parse_xml_to_array
snap,real=map(Path,sys.argv[1:])
def run(source,year,out,role='any'):
 sp.run([sys.executable,'-B',snap/'facets.py',source,'--start',str(year),'--end',str(year),'--role',role,'--unknown','exclude','--out',out],check=True,capture_output=True)
 return list(csv.DictReader((out/'facets.csv').open())),json.loads((out/'results.json').read_bytes()),json.loads((out/'selected.json').read_bytes())
def raw(clip):return '260101'+clip+' '*25
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)
 rr,res,sel=run(real,1957,t/'real')
 actual=parse_xml_to_array(str(real),strict=True)
 assert [x['raw008'] for x in rr]==[m['008'].data for m in actual]
 assert [m['id'] for m in sel]==['5637241']
 print('real 1957 reopened:', [(x['id'],x['type'],x['date1'],x['verdict']) for x in rr])
 ns='{http://www.loc.gov/MARC21/slim}'
 coll=ET.Element(ns+'collection')
 def add(name,raws):
  r=ET.SubElement(coll,ns+'record')
  if name is not None: ET.SubElement(r,ns+'controlfield',tag='001').text=name
  for field in raws: ET.SubElement(r,ns+'controlfield',tag='008').text=field
 for case in ['r19831857','t19821949','q19631966','i17651770','k17961896','c19849999','d19281941','e19uu0229','i19001900','i20001950']:
  add(case,[raw(case)])
 add('short',['200101s19']);add('duplicate',[raw('s2000    ')]*2);add(None,[raw('s1957    ')])
 source=t/'shelf.xml';ET.ElementTree(coll).write(source,encoding='utf-8')
 checks=[('r19831857','original',1857,'hit'),('r19831857','reissue',1857,'miss'),('t19821949','copyright',1949,'hit'),('q19631966','uncertain-single',1964,'possible'),('i17651770','collection-inclusive',1768,'hit'),('k17961896','collection-bulk',1850,'hit'),('c19849999','serial',2000,'possible'),('d19281941','serial',1942,'miss')]
 for i,(ident,role,year,want) in enumerate(checks):
  _,result,_=run(source,year,t/f'test{i}',role)
  assert next(r['verdict'] for r in result if r['id']==ident)==want
 print('eight independent role, uncertainty and open-boundary predictions passed')
 _,result,sel=run(source,1957,t/'damaged')
 for ident in ('short','duplicate','i20001950'):
  r=next(r for r in result if r['id']==ident);assert r['problems'] and r['verdict']=='unknown'
 assert result[-1]['id'] is None and result[-1]['verdict']=='hit' and result[-1]['problems']
 print('short/duplicate/reversed dates and missing 001 correctly identified')
 for year in (1971,1972):
  rr,res,sel=run(source,year,t/str(year),'detailed')
  match=next(r for r in rr if r['id']=='e19uu0229')
  print('19uu-02-29 queried',year,'returned',match['verdict'],'expected',('possible' if year==1972 else 'miss'),'export selected',any(x['id']==match['id'] for x in sel))
