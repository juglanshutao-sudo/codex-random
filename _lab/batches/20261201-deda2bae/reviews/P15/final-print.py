from pathlib import Path
import base64, csv, json, re, shutil, subprocess, sys
from playwright.sync_api import sync_playwright
from PIL import Image
root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else next(Path('/workspace/intake-deda/snapshots/P15/1c1fabad6039').glob('exposure-*'))
import tempfile
d=Path(tempfile.mkdtemp(prefix='deda-print-')) if len(sys.argv)<3 else Path(sys.argv[2]).resolve()
d.mkdir(parents=True,exist_ok=True)
shot=d/'nine-five'; out=d/'nine-five-output'
print('print evidence folder',d)
shutil.copytree(root/'demo',shot)
config=json.loads((shot/'shot.json').read_text());config['layers'].append('marker');(shot/'shot.json').write_text(json.dumps(config))
p=shot/'sheet.csv'
with p.open() as f: rows=list(csv.reader(f))[:10]
for i,row in enumerate(rows): row.insert(-1,'marker' if i==0 else ('lamp1' if i==1 else ('-' if i==9 else '.')))
rows[9][-1]='第九格交接 / PAGE TRANSFER'
with p.open('w',newline='') as f: csv.writer(f).writerows(rows)
subprocess.run([sys.executable,'-B',str(root/'shoot.py'),'render',str(shot),str(out)],check=True)
doc=(out/'proof.html').read_text()
def local_png(m):
    p=out/m[1];return 'src="data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()+'"'
html=re.sub(r'src="([^"]+\.png)"',local_png,doc)
with sync_playwright() as s:
    b=s.chromium.launch(executable_path='/usr/bin/chromium')
    pg=b.new_page();pg.set_content(html);pg.wait_for_function('Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)')
    pg.pdf(path=str(d/'cross-pages.pdf'),prefer_css_page_size=True,print_background=True)
    print('Chromium',b.version,'rendered embedded original output images',len(pg.locator('img').all()))
    b.close()
pdf=d/'cross-pages.pdf'
for page in range(1,5):
    txt=subprocess.check_output(['pdftotext','-layout','-f',str(page),'-l',str(page),str(pdf),'-']).decode()
    note='PAGE' in txt and 'TRANSFER' in txt
    print('page',page,'frame 9',bool(re.search(r'\b009\b',txt)),'layer marker', 'marker' in txt,'note',note)
    assert ('marker' in txt)==(page%2==0)
    assert note==(page>=3)
subprocess.run(['pdftoppm','-scale-to','800','-png',str(pdf),str(d/'cross')],check=True)
print('PDF pages',len(list(d.glob('cross-*.png'))),'final exported still',Image.open(out/'frames/00009.png').size)
