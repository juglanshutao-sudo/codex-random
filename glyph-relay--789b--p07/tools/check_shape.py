"""Verify Arabic run positioning, explicit subranges and failure cases via the CLI."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'evidence/invitation.audit.json'
ARABIC = ROOT/'examples/fonts/NaskhDesk.ttf'

def shape(*args, expected=0):
    p = subprocess.run([sys.executable,str(ROOT/'shape_run.py'),str(REPORT),*map(str,args)],
                       capture_output=True,text=True)
    assert p.returncode == expected and 'Traceback' not in p.stderr, (p.returncode,p.stdout,p.stderr)
    return json.loads(p.stdout) if expected == 0 else None

if __name__=='__main__':
    flags = ['--run',9,'--font',ARABIC,'--direction','rtl','--script','Arab','--language','ar']
    full = shape(*flags)
    assert full['text']=='القاعة' and full['script']=='Arab' and full['direction']=='rtl'
    assert [x['utf8_cluster'] for x in full['glyphs']]==[62,60,58,56,54,52]
    assert all(x['gid']>0 and x['advance'][0]>0 for x in full['glyphs'])
    part = shape(*flags,'--clusters',42,44)
    assert part['utf8']==[56,60] and part['text']=='قا'
    shape(*flags,'--clusters',39,51,expected=2)
    shape('--run',9,'--font',ROOT/'examples/fonts/Archive.ttf',expected=2)
    shape('--run',18,'--font',ARABIC,expected=2)
    print('PASS Arabic RTL glyph provenance, UPEM and positions, partial range and wrong font/range rejection')
