# Standalone replay: import the implementation adjacent to this archived review.
from pathlib import Path
import sys
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from examples.make_book import files,write
from pathlib import Path
import subprocess,sys,json
from tempfile import TemporaryDirectory
workspace=TemporaryDirectory()
def run(name,modify):
 f=files()
 modify(f)
 path=Path(workspace.name)/(name+'.epub');write(path,f)
 r=subprocess.run([sys.executable,'-B',str(PROJECT / 'cli.py'),'audit',str(path),'--format','json'],capture_output=True,text=True)
 rep=json.loads(r.stdout);print(name,r.returncode,rep.get('counts'),[(q['code'],q['severity']) for q in rep.get('findings',[])], rep.get('error'))
nav='Book/nav/pages.xhtml'; book='Book/publication.opf'
def reverse(f):
 x=f[nav]; marker='<ol><li><a href="../text/Opening.xhtml#iv">'
 a=x.index(marker)+4;b=x.index('</ol>',a);import re
 items=re.findall('<li>.*?</li>',x[a:b]);f[nav]=x[:a]+''.join(reversed(items))+x[b:]
def missing_id(f):
 f[book]=f[book].replace('<item id="bay"', '<item id="intro"')
def alt(f):
 f[nav]=f[nav].replace('#p1">1</a>', '#p1"><img src="thumb.svg" alt="1"/></a>')
def before(f):
 f[nav]=f[nav].replace('../text/Opening.xhtml#iv','../text/Opening.xhtml#lost')
def empty(f):
 x=f[nav]; a=x.index('<nav epub:type="page-list"'); f[nav]=x[:a]+'<nav epub:type="page-list"><ol/></nav></body></html>'
for name,fn in [('backwards',reverse),('dup-manifest',missing_id),('image-label',alt),('broken-fragment',before),('empty-list',empty)]:
 run(name,fn)
