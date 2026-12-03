"""Run from Line of Three root; explicit CLI tests plus raster cross-check."""
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as E
import subprocess, math, json, hashlib
from PIL import Image,ImageChops
import sys

N='{http://www.w3.org/2000/svg}'
E.register_namespace('',N[1:-1])
def cli(*args,code=0):
 p=subprocess.run(['python','press.py',*map(str,args)],text=True,capture_output=True)
 assert p.returncode==code,(args,p.returncode,p.stderr)
 return json.loads(p.stdout) if not code else p.stderr.strip()
def test_pair(tag,path,bad=False):
 if bad:
  for args in [('read',path,4,5),('budget',path,15,32,1,path.parent/('budget-'+tag))]:
   print(tag,args[0],cli(*args,code=2))
  assert not (path.parent/('budget-'+tag)/'budget.json').exists()
  return
 read=cli('read',path,4,5)['read']
 b=cli('budget',path,15,32,1,path.parent/('budget-'+tag))
 print(tag,'read',read,'weights',b['axis_weights'],'certified',b['certified'])
 return read
def labels(g): return {n.text:n for n in g.iter(N+'text')}
def mutate(path,base,fn):
 tree=E.parse(base);g=tree.find(f".//{N}g[@id='ruler-C']");fn(g)
 tree.write(path,encoding='utf-8',xml_declaration=True);return path
def position_change(g):
 for n in g.iter():
  for key in ('x','x1','x2'):
   if key in n.attrib: n.set(key,str(float(n.get(key))+12))
def reordered(g):
 nodes=list(g);g[:]=[]
 for i in range(2):
  nested=E.SubElement(g,N+'g')
  for n in reversed(nodes[i::2]):
   n.attrib.pop('data-labeled',None);n.attrib.pop('data-value',None)
   nested.append(n)
def swap(g):
 ns=labels(g);a,b=ns['20'],ns['30'];y=a.get('y');a.set('y',b.get('y'));b.set('y',y)
def detached(g):
 n=labels(g)['20'];n.set('x',str(float(n.get('x'))+2.2))
def to_gap(g):
 n=labels(g)['20'];n.set('y',str(float(n.get('y'))+2.1))
def double(g):
 for name,n in labels(g).items():n.text=format(float(name)*2,'.12g')
def exportsvg(path):
 pdf=path.with_suffix('.pdf');out=path.with_suffix('')
 subprocess.run(['inkscape',path,'--export-text-to-path','--export-filename='+str(pdf)],capture_output=True,check=True)
 subprocess.run(['pdftoppm','-f','1','-l','1','-r','100','-png',pdf,out],capture_output=True,check=True)
 return path.parent/(path.stem+'-1.png')

with TemporaryDirectory() as tmp:
 root=Path(tmp);out=root/'ink';cli('build','examples/ink.json',out)
 path=out/'plate.svg';plain=test_pair('normal',path)
 assert abs(plain-20)<1e-6
 print('normal SVG equals distributed plate',path.read_bytes()==Path('demo/ink/plate.svg').read_bytes())
 assert path.read_bytes()==Path('demo/ink/plate.svg').read_bytes()
 norm=exportsvg(path)
 reord=mutate(root/'reordered.svg',path,reordered)
 assert abs(test_pair('reordered no annotations',reord)-20)<1e-6
 p=exportsvg(reord)
 im1,im2=[Image.open(x).convert('RGB') for x in (p,norm)]
 delta=ImageChops.difference(im1,im2).getbbox()
 print('regrouped PDF pixel difference box',delta)
 # At these join pixels differently antialiased strokes can overlap. Nonetheless
 # there should be no material glyph change. Measure across label columns.
 assert ImageChops.difference(im1.crop((340,300,388,920)),im2.crop((340,300,388,920))).getbbox() is None
 shifted=mutate(root/'shifted.svg',path,position_change)
 v=test_pair('whole C moved +12 mm right',shifted)
 def axis(role):
  g=E.parse(path).find(f".//{N}g[@id='ruler-{role}']")
  return float(next(g.iter(N+'line')).get('x1')), {int(n.text):float(n.get('y'))-1 for n in g.iter(N+'text') if n.text.isdigit()}
 xa,aa=axis('A');xb,bb=axis('B');xc,cc=axis('C')
 cy=aa[4]+(bb[5]-aa[4])*(xc+12-xa)/(xb-xa)
 calculated=2*math.exp((cy-cc[2])/(cc[200]-cc[2])*math.log(100))
 print('shifted read from two outer numeral baselines + two endpoint labels',calculated,'difference',abs(v-calculated))
 assert abs(v-calculated)<1e-6
 doubled=mutate(root/'doubled.svg',path,double)
 assert abs(test_pair('all C numerals doubled',doubled)-40)<1e-6
 for tag,modify in [('swapped-20-30',swap),('one label outside horizontally',detached),('one label between ticks',to_gap)]:
  variant=mutate(root/(tag+'.svg'),path,modify);test_pair(tag,variant,True)
  if tag=='swapped-20-30' and len(sys.argv)>1:
   dest=Path(sys.argv[1]);dest.write_bytes(exportsvg(variant).read_bytes())
