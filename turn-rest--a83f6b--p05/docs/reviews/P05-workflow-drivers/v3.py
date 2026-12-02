"""Independent final-workflow acceptance cases through the public CLI."""
from pathlib import Path
import tempfile, subprocess, sys, json
from replay import settings, workspace

args = settings()
project = args.project_root
temporary = workspace()
d = Path(temporary.name)
app = project / 'turnrest.py'

def note(p, n, chord=False, voice='1', staff=1, offset=''):
    kind = '<rest/>' if p is None else f'<pitch><step>{p[0]}</step><octave>{p[1:]}</octave></pitch>'
    return f'<note{offset}>' + ('<chord/>' if chord else '') + f'{kind}<duration>{n}</duration><voice>{voice}</voice><staff>{staff}</staff></note>'

def score(path, b):
    a = f"""<measure number="X"><attributes><divisions>2</divisions></attributes><sound tempo="60"/>{note('A4', 2)}{note('F4', 2, True)}{note(None, 6)}</measure>"""
    page_break = '<print new-page="yes"/>'
    body = f"""<measure number="Y">{(page_break if b == 2 else '')}{note(None, 2)}{note('B3', 6, staff=2, voice='2')}</measure>"""
    c = f"""<measure number="Z">{(page_break if b == 3 else '')}{note('E3', 8)}</measure>"""
    path.write_text(f'<score-partwise><part id="Part">{a}{body}{c}</part></score-partwise>')

def run(*args):
    return subprocess.run([sys.executable, '-B', str(app), *map(str, args), '--format', 'json', '--minimum', '4', '--explain'], capture_output=True, text=True)
old = d / 'old.xml'
new = d / 'new.xml'
score(old, 2)
score(new, 3)
r = run(old, '--compare', new)
assert r.returncode == 0, r.stderr
j = json.loads(r.stdout)
t = j['turns'][0]
c = j['comparison']
assert t['seconds'] == 4 and t['before_seconds'] == 3 and (t['after_seconds'] == 1)
assert [(x['measure'], x['visit'], x['pitch'], x['voice'], x['staff']) for x in t['limits']['before']] == [('X', 1, 'A4', '1', '1'), ('X', 1, 'F4', '1', '1')]
assert [(x['measure'], x['visit'], x['pitch'], x['voice'], x['staff']) for x in t['limits']['after']] == [('Y', 2, 'B3', '2', '2')]
assert (c['flags_before'], c['flags_after']) == (0, 1)
assert [(a['visit'], (a['before'] or {}).get('result'), (a['after'] or {}).get('result')) for a in c['changes']] == [(2, 'window', None), (3, None, 'short')]
print('anchor 3+1:', [x['pitch'] for x in t['limits']['before']], '->', [x['pitch'] for x in t['limits']['after']], 'comparison', c['flags_before'], c['flags_after'], 'visits', [a['visit'] for a in c['changes']])
new.write_text(new.read_text().replace('tempo="60"', 'tempo="90"'))
r = run(old, '--compare', new)
print('tempo change', r.returncode, r.stderr.strip())
assert r.returncode == 2
old.write_text(old.read_text().replace('<note><pitch><step>B', '<note attack="-2"><pitch><step>B'))
r = run(old, '--windows-only')
assert r.returncode == 0 and (not json.loads(r.stdout)['turns'])
print('early attack: windows-only empty')
