import json,subprocess,sys
from pathlib import Path
from zipfile import ZipFile
d=Path.cwd()
src=next(d.glob('*p07'))
sample=src/'examples/childrens-literature.epub'
def audit(label,path):
    p=subprocess.run([sys.executable,'-B',src/'spine_walk.py',path,'--json'],capture_output=True,check=False,text=True)
    r=json.loads(p.stdout)
    group=r['renditions'][0]
    print(label,p.returncode,r['summary'],[(i['code'],i['location']) for i in group['issues']])
    return group
def change(label,old,new):
    out=d/('p07-'+label+'.epub')
    with ZipFile(sample) as inp,ZipFile(out,'w') as dst:
        for entry in inp.infolist():
            data=inp.read(entry)
            if entry.filename=='EPUB/nav.xhtml':
                assert data.count(old)==1
                data=data.replace(old,new)
            dst.writestr(entry,data)
    return out
normal=audit('sample',sample)
damaged=d/'p07-roundtrip-broken.epub'
fixed=d/'p07-roundtrip-fixed.epub'
for destination,start,opts in [(damaged,sample,[]),(fixed,damaged,['--repair'])]:
    destination.unlink(missing_ok=True)
    subprocess.run([sys.executable,'-B',src/'examples/editor_roundtrip.py',start,destination,*opts],check=True)
    audit(destination.name,destination)
picture=change('pic',b'>BIBLIOGRAPHY</a>',b'><img src="images/cover.png" alt="Bibliography in pictures" /></a>')
print('picture-only anchor:',audit('picture',picture)['toc'][1])
head=change('heading',b'<h2>THE CONTENTS</h2>',b'<h2><a href="nav.xhtml#toc">THE CONTENTS</a></h2>')
print('heading anchor:',audit('heading',head)['toc'][:2])
