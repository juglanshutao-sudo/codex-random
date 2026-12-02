"""Independent regression cases through the public CLI."""
from pathlib import Path
import json, sys, subprocess, tempfile
from replay import settings, workspace

args = settings()
project = args.project_root
temporary = workspace()
app = project / 'turnrest.py'
d = Path(temporary.name)
p = '<pitch><step>C</step><octave>4</octave></pitch>'
one = '<measure number="17"><attributes><divisions>2</divisions></attributes><direction><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>60</per-minute></metronome></direction-type></direction><note@>' + p + '<duration>6</duration></note><note><rest/><duration>2</duration></note></measure>'
two = '<measure number="18"><print new-page="yes"/><note><rest/><duration>4</duration></note><note>' + p + '<duration>4</duration></note></measure>'

def check(attr, other='', side='right'):
    score = d / 'turn.musicxml'
    score.write_text('<score-partwise version="4.0"><part id="P1">' + one.replace('@', attr) + two.replace('<print', other + '<print') + '</part></score-partwise>')
    r = subprocess.run([sys.executable, '-B', str(app), str(score), '--format', 'json', '--minimum', '3', '--first-side', side], capture_output=True, text=True)
    if other:
        assert r.returncode == 2 and 'measure 18' in r.stderr and ('backup' in r.stderr), r.stderr
        print('Malformed backup rejected at measure 18')
        return
    assert r.returncode == 0, r.stderr
    export = d / 'turn.json'
    export.write_text(r.stdout)
    report = json.loads(export.read_text())
    actual = [(t['before_seconds'], t['after_seconds'], t['result']) for t in report['turns']]
    expected = [] if side == 'left' else [(0, 2, 'short')] if attr else [(1, 2, 'window')]
    assert actual == expected, (actual, expected)
    print(attr or 'base', side, 'exit', r.returncode, 'turns', [(x['before_seconds'], x['after_seconds'], x['result']) for x in report['turns']], 'warnings', report['warnings'])
check('')
check('', side='left')
check(' release="2"')
check('', '<backup><duration>2</duration></backup>')
