"""Compile pinned QMK combo logic on a 1 ms host clock, then feed key edges."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
KEYS = {ch: 4+i for i,ch in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}
KEYS.update(dict(zip('1234567890',range(30,40))))
KEYS.update({'Enter':40, 'Esc':41, 'Backspace':42, 'Tab':43, 'Space':44})
NAMES = {v:k for k,v in KEYS.items()}

def build(directory):
    inc=Path(directory)
    for header in ('action keycodes quantum_keycodes process_auto_shift caps_word timer wait keyboard '
                   'keymap_common action_layer action_tapping action_util keymap_introspection').split():
        (inc/(header+'.h')).write_text('/* Host declarations provided by host.h. */\n')
    for mode in ['default','strict']:
        flags=['-DCOMBO_STRICT_TIMER'] if mode=='strict' else []
        subprocess.run(['cc','-std=c11','-O2',*flags,'-I',str(inc),'-I',str(ROOT/'upstream'),
                        '-include',str(ROOT/'host.h'),str(ROOT/'host.c'),str(ROOT/'upstream/process_combo.c'),
                        '-o',str(inc/mode)],check=True)

def run(directory,session):
    lines=[f"{session['term']} {len(session['rules'])}"]
    for r in session['rules']:
        lines.append(' '.join(map(str,[len(r['keys']),KEYS[r['action']],*(KEYS[k] for k in r['keys'])])))
    for e in session['events']:
        lines.append(f"{e['t']} {KEYS[e['key']]} {int(e['edge']=='down')}")
    out=subprocess.run([str(Path(directory)/session['mode'])],input='\n'.join(lines),text=True,capture_output=True,check=True)
    return [{'t':int(t),'key':NAMES[int(k)],'edge':'down' if p=='1' else 'up',
             'kind':'combo' if s=='C' else 'key'} for t,k,p,s in map(str.split,out.stdout.splitlines())]

def case(times, mode='default', nested=False):
    rules=[{'keys':list('ABC'),'action':'Tab'}]
    if nested: rules.insert(0,{'keys':list('AB'),'action':'Esc'})
    return {'term':40,'mode':mode,'rules':rules,'events':[
        {'t':t,'key':k,'edge':edge}
        for edge,ts in [('down',times),('up',[260,265,270])] for k,t in zip('ABC',ts)]}

if __name__=='__main__':
    cases=[('rolling',case([100,130,160])),('strict',case([100,130,160],'strict')),
           ('nested',case([100,110,120],nested=True)),('equal',case([100,130,170],nested=True)),
           ('over_by_one',case([100,130,171],nested=True))]
    with tempfile.TemporaryDirectory() as d:
        build(d)
        print(json.dumps({'commit':'9f76541b29056150cf57d69569a14a59e13995c7',
              'source_sha256':hashlib.sha256((ROOT/'upstream/process_combo.c').read_bytes()).hexdigest(),
              'cases':{name:{'session':s,'output':run(d,s)} for name,s in cases}},indent=2))
