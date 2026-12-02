"""Independent inspection of the issued record, including lossless PCM identity."""
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

from atlas import plate
from music import compile_score, pcm
from perform import cue, read


def rebuild_cells(ledger):
    # A second formulation: subtract the firing indicator at the current
    # position and gather incoming grains from its four adjacent indicators.
    g = np.array(ledger['initial'], dtype=int)
    for drop in ledger['drops']:
        x,y = drop['xy']
        assert int(g.sum()) == drop['before']
        g[y,x] += drop['add']
        for w in drop['waves']:
            active = g >= 4
            assert np.flatnonzero(active).tolist() == w['sites'], w['id']
            before = int(g.sum())
            pad = np.pad(active.astype(int), 1)
            g += (pad[1:-1,:-2] + pad[1:-1,2:] + pad[:-2,1:-1] +
                  pad[2:,1:-1] - 4*active)
            after = int(g.sum())
            assert (before,after,before-after) == (w['before'],w['after'],w['lost']), w['id']
        assert g.max() <= 3 and g.min() >= 0 and int(g.sum()) == drop['after']
    assert g.tolist() == ledger['final']


def verify():
    score = read('score.json')
    path = Path('edition')
    ledger = read(path/'ledger.json')
    assert ledger == compile_score(score)
    rebuild_cells(ledger)
    assert plate(ledger) == (path/'atlas.svg').read_text()
    assert cue(ledger,'album.flac') == (path/'album.cue').read_text()
    digest = lambda b: hashlib.sha256(b).hexdigest()
    probe = json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
            '-show_entries','stream=codec_name,sample_rate,channels,bits_per_raw_sample',
            '-of','json',path/'album.flac']))['streams'][0]
    assert (probe['codec_name'], probe['channels'], int(probe['sample_rate']),
            int(probe['bits_per_raw_sample'])) == ('flac',2,ledger['rate'],16)
    decoded = subprocess.check_output(['ffmpeg','-v','error','-i',path/'album.flac',
                                      '-f','s16le','-acodec','pcm_s16le','-'])
    recording = pcm(ledger)
    assert decoded == recording.tobytes()
    assert not np.any(np.abs(recording.astype(int)) >= 32767)
    movements = []
    for act in ledger['acts']:
        section = recording[act['start']:act['end']].astype(float)/32768
        rms = float(np.sqrt(np.mean(section**2)))
        side = float(np.sqrt(np.mean(((section[:,0]-section[:,1])/2)**2)))
        assert rms > .025 and side > .005
        events = [e for d in ledger['drops'] if d['id'].split('.')[0] == act['id']
                  for e in d['waves']]
        seconds = len(section)/ledger['rate']
        movements.append(dict(act=act['id'], waves=len(events), seconds=round(seconds,3),
                 waves_per_second=round(len(events)/seconds,3),
                 topplings=sum(len(w['sites']) for w in events), lost=sum(w['lost'] for w in events),
                 primary_midi_range=[min(w['voices'][0]['midi'] for w in events),
                                     max(w['voices'][0]['midi'] for w in events)],
                 rms_dbfs=round(20*np.log10(rms),2), side_dbfs=round(20*np.log10(side),2)))
    assert movements[1]['waves_per_second'] > 3*max(movements[i]['waves_per_second'] for i in (0,2))
    return dict(rate=ledger['rate'], frames=ledger['frames'], codec=probe, pcm_sha256=digest(decoded),
                peak=int(np.max(np.abs(recording))), opening=sum(map(sum,ledger['initial'])),
                added=sum(d['add'] for d in ledger['drops']), closing=sum(map(sum,ledger['final'])),
                movements=movements)


if __name__ == '__main__':
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
