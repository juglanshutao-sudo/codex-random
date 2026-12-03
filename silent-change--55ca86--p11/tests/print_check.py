"""Check both actual A4 output pages and make a review contact sheet."""
import re,subprocess,tempfile,json
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[1]
e=root/'evidence'/json.loads((root/'project.json').read_text())['version'].lower()
report=[]
for f in sorted((root/'demo').glob('*.pdf')):
    info=subprocess.check_output(['pdfinfo',str(f)],text=True)
    assert re.search(r'Pages:\s+2\b',info) and 'A4' in info
    for ix,required in [(1,'舞台监督总谱'),(2,'口袋卡')]:
        raw=subprocess.check_output(['pdftotext','-f',str(ix),'-l',str(ix),str(f),'-'],text=True)
        assert required in raw
    report.append(f'{f.name}: 2 A4 pages, master and pocket cards text decoded')
with tempfile.TemporaryDirectory() as temp:
    prefix=Path(temp)/'page'
    subprocess.run(['pdftoppm','-r','75','-png',str(root/'demo'/('lights-up-alternate-called.pdf' if e.name=='v3' else 'lights-up-called.pdf')),str(prefix)],check=True)
    a,b=[Image.open(str(prefix)+f'-{i}.png').convert('RGB') for i in (1,2)]
    both=Image.new('RGB',(a.width+b.width+12,a.height),(170,170,160))
    both.paste(a,(0,0));both.paste(b,(a.width+12,0));both.thumbnail((1000,900))
    both.save(e/'print-preview.png')
(e/'print.txt').write_text('\n'.join(report)+'\n')
print('\n'.join(report))
