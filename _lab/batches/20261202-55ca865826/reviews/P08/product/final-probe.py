"""Compose a two-page job and verify source inspection plus selective raster coverage."""
import csv,json,subprocess,sys
from pathlib import Path
import pikepdf
from PIL import Image
out=Path(sys.argv[1]);out.mkdir(parents=True)
src=Path('samples/paint/image-pattern.pdf');mask=src.with_name('masked.pdf'); dst=out/'two.pdf'
with pikepdf.open(src) as doc,pikepdf.open(mask) as m:
    doc.pages.append(m.pages[0]);doc.save(dst,fix_metadata_version=False)
j=json.loads(src.with_name('job.json').read_text());j['pages']=2
job=out/'job.json';job.write_text(json.dumps(j))
bundle=out/'handoff'
p=subprocess.run([sys.executable,'witness.py',dst,job,'--pages','1','--out',bundle],capture_output=True,text=True)
print(p.returncode,p.stdout.strip());assert p.returncode==1
d=json.loads((bundle/'receipt.json').read_text());items=list(csv.DictReader((bundle/'paint-sources.csv').open()))
for pg in [1,2]:
    states={c['rule']:c['state'] for c in d['checks'] if c['page']==pg}
    print('page',pg,states['ink.rendered'],states['content.coverage'],[(x['kind'],x['context']) for x in items if x['page']==str(pg)])
    assert states['ink.rendered']==states['content.coverage']==('pass' if pg==1 else 'unknown')
assert d['disposition']=='REVIEW'
for row in csv.DictReader((bundle/'inks.csv').open()):
    if row['page']=='1' and row['kind']=='spot':
        with Image.open(bundle/row['file']) as im: total=sum(im.histogram()[:255])
        print(row['ink'],row['file'],total)
        assert total==int(row['marked_pixels'])=={'Image/Ruby':1200,'Shade Violet':3200}[row['ink']]
assert not (bundle/'page-0002').exists()
