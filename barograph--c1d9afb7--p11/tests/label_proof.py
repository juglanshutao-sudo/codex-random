"""Measure real glyph bounds with Inkscape; optionally keep a PNG of a cut card."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = {'s': 'http://www.w3.org/2000/svg'}
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    env = dict(os.environ, XDG_CONFIG_HOME=str(work/'config'), XDG_CACHE_HOME=str(work/'cache'))
    source, sheet = work/'long.rhythm', work/'narrow.svg'
    names = ['Frame drum right', 'Frame drum left', 'Wood blocks']
    source.write_text('title: Narrow proof\nvoices: '+' | '.join(names) +
                      '\nmeter: 4/4\ntempo: 104\n'+'1 | 1 | 1\n'*12)
    subprocess.run([sys.executable,'-B',ROOT/'barograph.py',source,sheet,'--margin','35','--page','1'],
                   check=True,stdout=subprocess.DEVNULL)
    out = subprocess.check_output(['inkscape',sheet,'--query-all'],env=env,
                                  stderr=subprocess.DEVNULL,text=True)
    bounds = {fields[0]: [float(x)*25.4/96 for x in fields[1:]]
              for row in out.splitlines() if (fields:=row.split(','))[0].startswith('bar-')}
    root = ET.parse(sheet).getroot()
    cards = root.findall('.//s:g[@class="measure"]',NS)
    clearance = []
    for card in cards:
        items = card.findall('s:text[@class="voice-name"]',NS)
        assert [item.text for item in items]==names
        left,top,height = [float(card.get('data-'+k)) for k in ('x','top','height')]
        for item in items:
            x,y,w,h = bounds[item.get('id')]
            first = next(ev for ev in card.findall('s:g[@class="event"]',NS)
                         if ev.get('data-voice')==item.get('id').split('-')[-1])
            gap = float(first.get('data-x'))-2-(x+w)  # Start of staff.
            assert x>left and top<y<y+h<top+height and gap>=1, (item.text,x,gap)
            clearance.append(gap)
    print(f'{len(clearance)} actual glyph boxes, card width {cards[0].get("data-width")} mm, '
          f'minimum label-to-staff clearance {min(clearance):.3f} mm')
    if len(sys.argv)>1:
        # Export only the first card, cropped at its exact trim edges.
        card=cards[0]
        x,y,w,h = [float(card.get('data-'+k)) for k in ('x','top','width','height')]
        crop = ET.Element('svg',{'xmlns':NS['s'],'width':f'{w}mm','height':f'{h}mm',
                                 'viewBox':f'{x} {y} {w} {h}'})
        crop.append(card)
        ET.ElementTree(crop).write(work/'crop.svg')
        subprocess.run(['inkscape',work/'crop.svg','--export-width=560','--export-background=white',
                        '--export-background-opacity=1','--export-filename='+str(Path(sys.argv[1]).resolve())],
                       env=env,check=True,stderr=subprocess.DEVNULL)
