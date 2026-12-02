"""Run inside a fresh extracted P07 snapshot, require the original and amended reports to diverge."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

def run(*args):
    return subprocess.run([sys.executable, *map(str,args)], capture_output=True,text=True)

with tempfile.TemporaryDirectory() as d:
    folder = Path(d)
    text = folder / 'input'
    text.write_text('A\r\ne\u0301 👩\u200d🔬')
    fonts=['Dispatch','Archive','Signals']
    params=['--text',str(text)]
    for name in fonts:
        params += ['--font',f'examples/fonts/{name}.ttf']
    clean = folder / 'report.json'
    assert run('glyph_relay.py','audit','--out',clean,*params).returncode==0
    assert run('glyph_relay.py','replay',clean,*params).returncode==0
    assert run('glyph_relay.py','inspect',clean,'--cluster','0').returncode==0
    report=json.loads(clean.read_text())
    for field, value in [('gid',0),('code','U+4E00')]:
        mutated=copy.deepcopy(report)
        mutated['clusters'][0]['candidates'][0]['covered'][0][field]=value
        bad=folder/(field+'.json')
        bad.write_text(json.dumps(mutated))
        result=run('glyph_relay.py','inspect',bad,'--cluster','0')
        print(field, value, result.returncode, result.stderr.strip())
        assert result.returncode==2 and 'Traceback' not in result.stderr
