from pathlib import Path
import sys
import tempfile, wave, os, subprocess
import numpy as np

root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else next(Path('/workspace/intake-deda/snapshots/P11/8d4f25592a19').glob('grain-*'))
paths=[root/v for v in (root/'album.m3u8').read_text().splitlines() if v and not v.startswith('#')]
with tempfile.TemporaryDirectory() as temp:
    for p in [root/'album/source.wav',*paths,root/'album/comparison.wav',root/'album/attack-study.wav']:
        playback=Path(temp)/'out.raw'
        result=subprocess.run(['ffplay','-v','warning','-autoexit','-nodisp',str(p)],
            env={**os.environ,'SDL_AUDIODRIVER':'disk','SDL_DISKAUDIOFILE':str(playback),'SDL_DISKAUDIODELAY':'4'},
            capture_output=True,check=True)
        x=np.fromfile(playback,dtype='<i2')
        with wave.open(str(p)) as w:
            y=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
        nonzero=np.flatnonzero(x); active=np.flatnonzero(y)
        exact=np.array_equal(x[nonzero[0]:nonzero[-1]+1],y[active[0]:active[-1]+1])
        assert exact, p.name
        print(p.name,'SDL bytes',x.nbytes,'nonzero samples',len(nonzero),'trimmed PCM matches source',exact,flush=True)
