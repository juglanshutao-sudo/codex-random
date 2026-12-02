"""Exercise the public CLI in fresh processes and inspect the emitted documents."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'examples/relay.rhythm'
NS = {'s':'http://www.w3.org/2000/svg'}


def run(source, path, *args, ok=True):
    p = subprocess.run([sys.executable,'-B',str(ROOT/'barograph.py'),source,path,*args],
                       cwd=ROOT,capture_output=True,text=True)
    assert (p.returncode==0)==ok, (p.stdout,p.stderr)
    print(p.stdout.strip().replace(str(path),path.name) if ok else p.stderr.strip())
    return path.read_bytes() if ok else None


with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    score = folder/'editable.rhythm'
    score.write_bytes(SOURCE.read_bytes())
    sheet = folder/'practice.svg'
    first = run(score,sheet)
    assert first==run(score,sheet)
    text = score.read_text()
    revised = text.replace('4 4 8 8 4 | 2 2','8 8 4 8 8 4 | 2 2',1)
    assert revised != text
    score.write_text(revised)
    changed = run(score,sheet)
    def events(data):
        return len(ET.fromstring(data).findall('.//s:g[@class="event"]',NS))
    assert events(changed)==events(first)+1
    assert sha256(first).digest()!=sha256(changed).digest()
    print('reopen deterministic; edited first beat:',events(first),'→',events(changed),'events')
    score.write_text(revised.replace('8 8 4 8 8 4 | 2 2','8 8 4 8 8 4 | 2',1))
    run(score,sheet,ok=False)
    assert sheet.read_bytes()==changed
    score.write_text(revised)
    assert run(score,sheet)==changed
    print('invalid source preserved previous output; repair reproduced edited sheet')
    # A new margin and paper size give another real edition of the same score.
    book = run(score,folder/'letter.html','--paper','letter','--margin','28')
    page_count = book.count(b'<svg ')
    assert page_count>=2
    print('reflow to US Letter, margin 28 mm:',page_count,'pages')
    for number in range(1,page_count+1):
        page = run(score,folder/f'letter-{number}.svg','--paper','letter','--margin','28','--page',str(number))
        assert ET.fromstring(page).get('viewBox')=='0 0 215.9 279.4'
    root=ET.fromstring(first)
    bounds=[]
    for g in root.findall('.//s:g[@class="measure"]',NS):
        x,w,y,h = (float(g.get('data-'+s)) for s in ('x','width','top','height'))
        assert 15.999<=x<x+w<=194.001 and 16<=y<y+h<276
        bounds.append(w)
    print(f'A4 card widths {min(bounds):.3f}–{max(bounds):.3f} mm; all {len(bounds)} unbroken')
