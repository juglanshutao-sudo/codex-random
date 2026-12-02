"""Run the actual CLI for each demonstration and retain its outputs."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
for example, args in [
        ('harbor',['--solve','200','--slot','1A']),
        ('three-berths',['--style','fully-checked','--slot','2A']),
        ('matching-trap',['--solve','1000']),
        ('tidal-locks',['--slot','1A'])]:
    result = subprocess.run([sys.executable,'-u','cross_slot.py',f'examples/{example}.json',*args,
                             '--json', f'evidence/{example}.json'],
                            cwd=root, capture_output=True, text=True, check=True)
    (root/'evidence'/f'{example}.txt').write_text(result.stdout)
commands = ['show 1A','lock 1A ABSENT','unlock 2D','undo','unlock 2D','solve 200',
            'save evidence/session-puzzle.json','export evidence/session-report.json','quit']
result = subprocess.run([sys.executable,'-u','cross_slot.py','examples/tidal-locks.json','--session'],
                        cwd=root,input='\n'.join(commands), stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,text=True,check=True)
(root/'evidence'/'session.txt').write_text('INPUT\n'+'\n'.join(commands)+'\n\nOUTPUT\n'+result.stdout)
report=json.loads((root/'evidence'/'session-report.json').read_text())
assert report['exact']['solution']['grid'] == ['CAT','ORE','DEN']
print('Saved four CLI audits and the edit / undo / repair / save / export session.')
