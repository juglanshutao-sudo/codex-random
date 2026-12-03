"""Independently reopen exported HTML and inspect image provenance across neighboring cells."""
from pathlib import Path
import base64, hashlib, json, re, subprocess as sp, sys, tempfile
from html.parser import HTMLParser
from nbconvert import HTMLExporter
import nbformat

snap, real = map(Path,sys.argv[1:])
class Images(HTMLParser):
 def __init__(self): super().__init__();self.urls=[]
 def handle_starttag(self,tag,attrs):
  if tag=='img':self.urls.append(dict(attrs).get('src',''))
def sha(data):return hashlib.sha256(data).hexdigest()
def cli(*args):
 return sp.run([sys.executable,'-B',*args],capture_output=True,text=True)
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);orig=sha(real.read_bytes());out=t/'live'
 cli(snap/'export.py',real,out).check_returncode()
 htmlref,_=HTMLExporter().from_notebook_node(nbformat.read(real,as_version=4))
 oracle=Images();oracle.feed(htmlref)
 expected=[sha(base64.b64decode(x.split(',',1)[1])) for x in oracle.urls if x.startswith('data:image/')]
 local=Images();local.feed(sp.check_output(['pandoc','-f','commonmark','-t','html',out/'book.md'],text=True))
 actual=[sha((out/u).read_bytes()) for u in local.urls]
 assert len(expected)==2 and actual==expected and actual[0]!=actual[1]
 print('nbconvert upstream image hashes:',*actual)
 man=json.loads((out/'manifest.json').read_text())
 assert [v['cell'] for v in man['references']]==[1,2]
 out2=t/'again';cli(snap/'export.py',real,out2).check_returncode()
 assert all((out2/f.relative_to(out)).read_bytes()==f.read_bytes() for f in out.rglob('*') if f.is_file())
 assert sha(real.read_bytes())==orig
 print('deterministic second export and unchanged input:',orig)
 # Swap the two actual Markdown references, leaving the correct images/manifest untouched.
 book=(out/'book.md').read_text()
 a,b=local.urls
 (out/'book.md').write_text(book.replace(a,'!REVIEW-TMP!').replace(b,a).replace('!REVIEW-TMP!',b))
 audit=cli(snap/'checks/check_package.py',out,real)
 assert audit.returncode!=0
 print('swapped images across cells:',audit.returncode,audit.stdout.strip(),audit.stderr.strip())
 # A notebook with an independently authored real reference, a fenced decoy and a missing key.
 svg='<svg xmlns="http://www.w3.org/2000/svg"><circle r="3"/></svg>'
 cell=dict(cell_type='markdown',metadata={},attachments={'alias.svg':{'image/svg+xml':svg}},source=['![valid][x]\n\n','[x]: attachment:alias.svg\n\n','~~~\n![no](attachment:fenced)\n~~~\n','![missing](attachment:absent)'])
 c2=dict(cell_type='markdown',metadata={},attachments={'other.svg':{'image/svg+xml':svg}},source='![other](attachment:other.svg)\n\n<img src="attachment:other.svg" alt="figure">')
 model=t/'lesson.ipynb';model.write_text(json.dumps(dict(nbformat=4,nbformat_minor=4,metadata={},cells=[cell,c2])))
 output=t/'lesson';z=cli(snap/'export.py',model,output);assert z.returncode==1
 m=json.loads((output/'manifest.json').read_text());refs=m['references']
 assert [(r['cell'],r['key'],r['status']) for r in refs]==[(1,'alias.svg','exported'),(1,'absent','missing'),(2,'other.svg','exported'),(2,'other.svg','exported')]
 assert refs[0]['path']==refs[2]['path'] and (output/refs[0]['path']).read_bytes()==svg.encode()
 assert not m['warnings'] and refs[-1]['syntax']=='html-img' and refs[-1]['path']==refs[0]['path']
 rendered=Images();rendered.feed(sp.check_output(['pandoc','-f','commonmark','-t','html',output/'book.md'],text=True))
 assert rendered.urls.count(refs[0]['path'])==3 and 'attachment:absent' in rendered.urls
 print('three matching local images from Markdown and raw HTML, unresolved missing key diagnosed')
 # Real image bytes in two HTML-only tags, one per cell, with width, alt and mixed quoting.
 mod=json.loads(real.read_bytes())
 for i,cell in enumerate(mod['cells'],1):
  cell['source']=f"<div><img width='{100*i}'\n alt='plot {i}' src=attachment:image.png></div>"
 realhtml=t/'html.ipynb';realhtml.write_text(json.dumps(mod))
 pkg=t/'html';cli(snap/'export.py',realhtml,pkg).check_returncode()
 reopened=sp.check_output(['pandoc','-f','commonmark','-t','html',pkg/'book.md'],text=True)
 parsed=Images();parsed.feed(reopened)
 assert [sha((pkg/link).read_bytes()) for link in parsed.urls]==expected
 for i in (1,2):
  assert f"width='{100*i}'" in reopened and f"alt='plot {i}'" in reopened
 cli(snap/'checks/check_package.py',pkg,realhtml).check_returncode()
 print('reopened valid HTML-only real assets preserve two ordered hashes and width/alt')
 # Reorder files within ONE supported cell with two separate images.
 m1=mod['cells'][0]
 m1['attachments']['other.png']=mod['cells'][1]['attachments']['image.png']
 m1['source']='![one](attachment:image.png)\n\n<img src="attachment:other.png">'
 mod['cells']=[m1]
 single=t/'single.ipynb';single.write_text(json.dumps(mod));pkg=t/'single'
 cli(snap/'export.py',single,pkg).check_returncode()
 book=(pkg/'book.md').read_text();a,b=[r['path'] for r in json.loads((pkg/'manifest.json').read_text())['references']]
 (pkg/'book.md').write_text(book.replace(a,'SWAP').replace(b,a).replace('SWAP',b))
 assert cli(snap/'checks/check_package.py',pkg,single).returncode!=0
 # Scope boundary: ambiguous markup is diagnostic and is not considered a successful handoff.
 m1['source']='<img src="attachment:image.png" src="attachment:other.png">\n\n<img srcset="attachment:other.png 2x">'
 single.write_text(json.dumps(mod));pkg=t/'ambiguous';assert cli(snap/'export.py',single,pkg).returncode==1
 warn=json.loads((pkg/'manifest.json').read_text())['warnings']
 assert {'html-srcset','html-duplicate-src'}<={r['kind'] for r in warn}
 print('within-cell path swap rejected; duplicate src and attachment srcset diagnosed')
