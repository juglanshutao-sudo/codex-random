"""Play the original P11 regression fixture and independently verify its geometry."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('repository',type=Path)
parser.add_argument('output',type=Path)
parser.add_argument('--whole-edition',action='store_true',help='also play all 79 seconds of the published suite')
args=parser.parse_args()
project=next(args.repository.resolve().glob('fence-echo*--p11'))
out=args.output.resolve()
out.mkdir(parents=True,exist_ok=True)
fixture=Path(__file__).resolve().parent/'inputs'/'river.json'
spec=json.loads(fixture.read_text())
env=dict(os.environ,MPLCONFIGDIR=str(out/'matplotlib-cache'),PYTHONDONTWRITEBYTECODE='1')

def call(argv,**opts):
    return subprocess.run(argv,cwd=project,env=env,**opts)

call([sys.executable,'audition.py',fixture,'5','21.25',out/'river-pair'],stdout=subprocess.DEVNULL,check=True)
call([sys.executable,'make_score.py','--score',fixture,'--out',out/'river.pdf'],check=True)
call(['pdftoppm','-scale-to','1070','-png',out/'river.pdf',out/'river-page'],check=True)
call(['pdftoppm','-scale-to','1100','-png',project/'walking-score.pdf',out/'edition-page'],check=True)
call(['pdftotext','-layout',out/'river.pdf',out/'river.txt'],check=True)
report=json.loads((out/'river-pair'/'timing.json').read_text())

def positions(t):
    times=[r[0] for r in spec['path']]
    return [np.interp(t,times,[r[i] for r in spec['path']]) for i in (1,2,3,4)]

assert report['times_on_route_s']==[3.15,21.25]
assert [s['seconds'] for s in report['segments']]==[0,1,2,3]
for t,side in zip(report['times_on_route_s'],'AB'):
    sx,sy,lx,ly=positions(t)
    for ear,offset in enumerate([-.09,.09]):
        echoes=[(math.hypot(sx-x-n*step,sy-y)+math.hypot(lx+offset-x-n*step,ly-y))/343*1000
                for x,y,step,count in spec['rows'] for n in range(count)]
        received=report['arrivals_ms_by_ear'][side][ear]
        assert abs(received['first_return_ms']-min(echoes))<1e-10
        assert abs(received['last_return_ms']-max(echoes))<1e-10
        print(side,ear,'first/last return (ms)',round(min(echoes),4),round(max(echoes),4))
with wave.open(str(out/'river-pair'/'pair.wav'),'rb') as wav:
    assert (wav.getframerate(),wav.getnchannels(),wav.getnframes())==(48000,2,192000)
    pcm=np.frombuffer(wav.readframes(wav.getnframes()),'<i2').reshape(4,48000,2).astype(float)
dry_residual=abs((pcm[0]-pcm[2])-(pcm[1]-pcm[3])).max()
wet_diff=np.sqrt(((pcm[2]-pcm[3])**2).mean())
assert dry_residual<=1 and wet_diff>0
print('PCM dry max residual, wet RMS difference',dry_residual,wet_diff)
assert call([sys.executable,'audition.py',fixture,'5','21.25',out/'river-pair']).returncode==2
assert call([sys.executable,'audition.py',fixture,'50000','5',out/'bad-index']).returncode==2
assert not (out/'bad-index').exists()
tracks=[project/'listen'/'gate-audition'/'pair.wav',out/'river-pair'/'pair.wav']
if args.whole_edition:
    playlist=next((project/'listen').glob('*.m3u'))
    tracks += [playlist.parent/s for s in playlist.read_text().splitlines() if s and not s.startswith('#')]
for index,source in enumerate(tracks,1):
    target=out/f'playback-{index}.pcm'
    subprocess.run(['ffplay','-nodisp','-autoexit','-loglevel','error',source],check=True,
                   env=dict(env,SDL_AUDIODRIVER='disk',SDL_DISKAUDIOFILE=str(target)))
    assert target.stat().st_size>0
    print('FFplay SDL disk output:',source.name,target.stat().st_size,'bytes')
print('Fixture SHA256',hashlib.sha256(fixture.read_bytes()).hexdigest())
print('PDF images to inspect:',[p.name for p in sorted(out.glob('river-page-*.png'))])
