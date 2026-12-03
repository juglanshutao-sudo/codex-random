from pathlib import Path
import json,csv,sys,subprocess,pikepdf as p
from PIL import Image
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
def run(tag,pdf,job):
 q=dest/tag
 r=subprocess.run([sys.executable,'witness.py',pdf,job,'--out',q],capture_output=True,text=True)
 print(tag,r.returncode,r.stdout.strip(),r.stderr.strip())
 if not (q/'receipt.json').exists():return
 d=json.loads((q/'receipt.json').read_text()); rows=list(csv.DictReader((q/'inks.csv').open()))
 print('rows',[(i['ink'],i['plate_status'],i['marked_pixels']) for i in rows]);print('issues',[(x['rule'],x['state'],x['evidence'].get('reason')) for x in d['checks'] if x['state']!='pass'])
 for i in rows:
  if i['file']:
   with Image.open(q/i['file']) as im: assert int(i['marked_pixels'])==sum(im.histogram()[:255])
src='samples/control/two-inks.pdf'
run('real','samples/openprinting/a4-portrait-vector-color.pdf','samples/openprinting/job.json')
run('hold','samples/control/case-split.pdf','samples/control/job.json')
for i,ink in enumerate(['Warm/Red','Warning Red','Café','Amber #1','Amber(opaque)']):
 pdf=dest/f'controls-{i}.pdf'; job=dest/f'order-{i}.json'
 with p.open(src) as doc:
  colors=doc.pages[0].obj.Resources.XObject.Marks.Resources.ColorSpace
  colors.A[1]=p.Name('/'+ink);colors.Both[1][0]=p.Name('/'+ink)
  doc.save(pdf,fix_metadata_version=False)
 j=json.loads(Path('samples/control/job.json').read_text());j['allowed_spots']=[ink,'Violet'];job.write_text(json.dumps(j))
 run('spot'+str(i),pdf,job)
