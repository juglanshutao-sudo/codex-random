"""Verify three revised user workflows from the common parent of Git-archived projects."""
from pathlib import Path
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import wave

import numpy as np

base = Path(sys.argv[1]).resolve()
temp = tempfile.TemporaryDirectory()
work = Path(temp.name)

def cli(project, *args, commands=None, width=None, check=True):
    env = os.environ.copy()
    if width:
        env['COLUMNS'] = str(width)
    return subprocess.run([sys.executable, *map(str, args)], cwd=base/project,
                          input=commands, capture_output=True, env=env, check=check)

score = 'four-corners--fd6--p09'
pcm_file = work/'bass.wav'
cli(score, 'four_corners.py', 'rehearse', pcm_file, '--part', 'bass', '--tonic', 'F3',
    '--bpm', '84', '--from-bar', '5', '--to-bar', '9', '--cycles', '3')
with wave.open(str(pcm_file)) as f:
    rate = f.getframerate()
    raw = np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, 2)
blocks = np.array_split(raw, 6)
assert all(np.array_equal(a, b) for a, b in zip(blocks[:-2], blocks[2:]))
residual = blocks[0].mean(axis=1) - blocks[1].mean(axis=1)
beat = rate*60/84
assert not np.any(residual[:round(4*beat)])  # identical count-in
offset = 8  # preparation and bar 5 precede bass entry
obs = []
for key, duration in zip((41,43,45,48,46,45,41),(1.5,.5,1,1,2,1,1)):
    seg = residual[round((offset+.12)*beat):round((offset+duration-.12)*beat)]
    amp = np.abs(np.fft.rfft(seg*np.hanning(len(seg)), 262144))
    measured = np.argmax(amp)*rate/262144
    expected = 440*2**((key-69)/12)
    obs.append(round(measured,3))
    assert abs(1200*math.log2(measured/expected)) < 2
    offset += duration
print('P09 six equal pass frames:',len(blocks[0]),'WAV seconds:',len(raw)/rate,'bass Hz:',obs)

facet = 'facet-ledger--fd6--p10'
design={'title':'Rotated lock','blank_mm':[2,4,6],'gear':16,'tiers':[
    {'name':'Baseline','side':'crown','angle_deg':0,'indices':[0],'offset_mm':.75},
    {'name':'Rotated locked cut','side':'crown','angle_deg':45,'indices':[4],
     'through_faces':['rough-X','rough+Y','F001']}]}
ds=work/'design.json'
ds.write_text(json.dumps(design)); dest=work/'proof'
cli(facet,'facet.py','proof',ds,dest)
cli(facet,'facet.py','verify',dest)
s=json.loads((dest/'ledger.json').read_text())['steps'][-1]
assert np.allclose(s['target_xyz_mm'],[-1,2,.75])
assert abs(s['offset_mm']+0.25/math.sqrt(2))<1e-12
assert abs(s['volume_mm3']-22)<1e-12
assert abs(s['cap_area_mm2']-8*math.sqrt(2))<1e-12
print('P10 rotated prism:',s['target_xyz_mm'],s['offset_mm'],s['volume_mm3'],s['cap_area_mm2'])
design['tiers'][-1]['indices']=[4,8]
ds.write_text(json.dumps(design))
failure=cli(facet,'facet.py','proof',ds,work/'invalid',check=False)
assert failure.returncode==2 and not (work/'invalid').exists()
print('P10 lost live meet:',failure.stderr.decode().strip())

game = 'echo-conservatory--fd6--p12'
before,after,done=[work/n for n in ('before.json','after.json','done.json')]
commands=f'save {before}\nsurvey\nmap\nsave {after}\n1\nsurvey\nwait\n2\nsurvey\nsave {done}\nquit\n'
screen=cli(game,'game.py','--plain','--room','silt',commands=commands.encode(),width=39).stdout
assert before.read_bytes()==after.read_bytes()
assert not any(b in screen for b in (b'\r',b'\x1b',b'field>'))
assert max(map(len,screen.splitlines())) <= 39
surveys=re.findall(r'CHOICE SURVEY\n(.+?)(?: E C H O|$)',screen.decode(),re.S)
assert len(surveys)==3
assert '1: restore in 3 beats' in surveys[0] and '2: restore in 3 beats' in surveys[0]
assert 'wait: restore in 4 beats' in surveys[0]
assert surveys[1].count('no restoration')==2 and 'wait: restore in 2 beats' in surveys[1]
assert 'This chamber has ended.' in surveys[2]
reply=cli(game,'game.py','--replay',done).stdout.decode().splitlines()[-1]
assert reply.endswith('1 room in journal')
print('P12 surveys: 3/3/4; unreachable/unreachable/2; ended. Replay:',reply)
