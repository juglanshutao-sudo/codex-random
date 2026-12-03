"""Reopen the pair, audit its actual PCM, and exercise the public composer/player."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
from xml.etree import ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT/'examples/one-tick'


def cli(*args, success=True):
    run = subprocess.run([sys.executable,'-B',str(ROOT/'aperture.py'),*map(str,args)],
                         env=dict(os.environ, SDL_AUDIODRIVER='dummy',OPENBLAS_NUM_THREADS='1'),
                         capture_output=True,text=True)
    assert (run.returncode == 0) == success, (args, run.returncode, run.stderr)
    if not success:
        assert run.stderr.strip(), args
    return run


def hashes(directory):
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(directory.iterdir())}


def get_pcm(file):
    with wave.open(str(file),'rb') as f:
        assert f.getsampwidth()==2 and f.getframerate()==48000 and f.getnchannels()==1
        return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')


def blind_clips(directory):
    pcm=get_pcm(directory/'blind.wav')
    with (directory/'key.tsv').open(encoding='utf-8') as f:
        rows=list(csv.reader(f,delimiter='\t'))[1:]
    return {r[1]:hashlib.sha256(pcm[i*96000:(i+1)*96000].tobytes()).hexdigest() for i,r in enumerate(rows)}


def inspect_pair(directory):
    before=json.loads((directory/'before.json').read_text())
    after=json.loads((directory/'after.json').read_text())
    recipe=json.loads((directory/'comparison.json').read_text())
    base=next(r for r in before['rings'] if r['id']=='fold')
    modified=next(r for r in after['rings'] if r['id']=='fold')
    assert 'move' not in base and modified.pop('move')==[[7,2,1]]
    assert after==before
    assert recipe['change']['before_tick']==682 and recipe['change']['after_tick']==683
    text=' '.join(ET.parse(directory/'aperture.svg').getroot().itertext())
    assert all(word in text for word in ('682 格','683 格','12.5 ms','100 ms','560 Hz','第 8 组','第 3 孔'))
    sound=get_pcm(directory/'pair.wav')
    assert len(sound)==384000
    a,b,a2,b2=np.split(sound,4)
    assert np.array_equal(a,a2) and np.array_equal(b,b2) and not np.array_equal(a,b)
    assert not np.any(a[72000:]) and not np.any(b[72000:])
    # Exactly five whole revolutions have elapsed at 0.5 seconds.
    take_a,take_b=[take[24000:28800].astype(float) for take in (a,b)]
    changed=np.flatnonzero(take_a-take_b)
    assert abs(int(changed[0])-682*4800/720)<32 and abs(int(changed[-1])-683*4800/720)<32
    maxima=[int(np.argmax(t[4510:4590]))+4510 for t in (take_a,take_b)]
    assert all(abs(f-tick*4800/720)<.5 for f,tick in zip(maxima,(682,683)))
    assert np.array_equal(take_a,np.roll(take_a,600))
    assert not np.array_equal(take_b,np.roll(take_b,600))
    table={}
    for name,take in zip(('A','B'),(a,b)):
        x=take[12000:60000].astype(float)
        peak=int(np.argmax(np.abs(np.fft.rfft(x-x.mean()))[1:])+1)
        rms_db=20*np.log10(np.sqrt(np.mean((x/32768)**2)))
        assert peak==recipe['takes'][name]['peak_hz']==560
        assert abs(rms_db-recipe['takes'][name]['rms_dbfs'])<1e-9
        assert np.array_equal(x[:-4800],x[4800:])
        table[name]=dict(peak_hz=peak,rms_dbfs=rms_db)
    return dict(takes=table,frames=len(sound),changed_code_interval_in_turn=[int(changed[0]),int(changed[-1])],
                peak_frames_in_turn=maxima,changed_codes_in_turn=len(changed))


def run_checks(play):
    data=inspect_pair(SAMPLE)
    with tempfile.TemporaryDirectory() as tmp:
        temp=Path(tmp)
        fresh=temp/'reopened-pair'
        cli('compare',SAMPLE,fresh)
        assert hashes(fresh)==hashes(SAMPLE)
        data['pair_reopen_sha256']=hashes(fresh)
        # Cancel an existing modification, then cross the zero-degree seam.
        undo=temp/'undo'
        cli('compare',SAMPLE/'after.json',undo,'--ring','fold','--move',8,3,-1)
        assert json.loads((undo/'after.json').read_text()) == json.loads((SAMPLE/'before.json').read_text())
        seam=temp/'seam'
        cli('compare',SAMPLE,seam,'--move',1,1,-1)
        edit=json.loads((seam/'comparison.json').read_text())['change']
        assert (edit['before_tick'],edit['after_tick'])==(0,719)
        data['tested_moves']=['682 to 683','683 to 682','0 to 719']
        bads={'no shift':(8,3,0),'invalid hole':(8,4,1),'overlapping holes':(8,3,-26)}
        data['rejected_moves']={}
        for label,move in bads.items():
            target=temp/'invalid'
            failure=cli('compare',SAMPLE,target,'--move',*move,success=False)
            assert not target.exists()
            data['rejected_moves'][label]=failure.returncode
        cli('compare',SAMPLE,fresh,success=False)
        assert hashes(fresh)==hashes(SAMPLE)
        edited_album=temp/'edited-album'
        cli('render',fresh/'after.json',edited_album)
        with wave.open(str(edited_album/'triptych.wav'),'rb') as f:
            assert (f.getframerate(),f.getnchannels(),f.getnframes())==(48000,2,1748571)
        new_hash=hashes(edited_album)['triptych.wav']
        assert new_hash!=hashes(ROOT/'demo')['triptych.wav']
        data['after_score_album_sha256']=new_hash
        reference=blind_clips(ROOT/'demo')
        first=temp/'seven'
        cli('render',ROOT/'examples/triptych.json',first,'--seed',7)
        source=first/'score.json'
        sequences={}
        for n in (7,19):
            chosen=first if n==7 else temp/'nineteen'
            if n==19:
                cli('render',source,chosen,'--seed',19)
            reopened=temp/f'edition-{n}'
            cli('render',chosen/'score.json',reopened)
            assert hashes(chosen)==hashes(reopened) and blind_clips(reopened)==reference
            sequences[str(n)]=list(blind_clips(reopened))
        assert sequences['7']!=sequences['19']
        data['seeds_with_identical_eight_file_reopen_and_matching_audio']=sequences
        if play:
            actions=[('pair',('listen',fresh,'--pair')),
                     ('reopened movement',('listen',reopened,'--movement',2)),
                     ('reopened blind',('listen',reopened,'--blind'))]
            with ThreadPoolExecutor(max_workers=len(actions)) as pool:
                futures=[pool.submit(cli,*args) for _,args in actions]
                data['FFplay_SDL_dummy_exit']={key:f.result().returncode for (key,_),f in zip(actions,futures)}
    return data


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--play',action='store_true',help='Requires FFplay; play through a clocked dummy audio sink.')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    output=json.dumps(run_checks(args.play),ensure_ascii=False,indent=2)+'\n'
    if args.report:
        args.report.write_text(output,encoding='utf-8')
    print(output)
