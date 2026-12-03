"""Reopen delivered partner tracks and independently check counts, timing and subtraction."""
import csv
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
import numpy as np
from score import ROOT
from verify import read_wav

RATE = 24000

def generate(part, passage, mode, repeats, path):
    subprocess.run([sys.executable,str(ROOT/'src/practice.py'),
                    '--part',part,'--passage',passage,'--mode',mode,
                    '--repeat',str(repeats),'--no-count','--output',str(path)],check=True)
    return read_wav(path)

def main():
    pcm=read_wav(ROOT/'audio/01-one-length.wav')
    reports=[]
    with tempfile.TemporaryDirectory() as temporary:
        folder=Path(temporary)
        for part,section,start,pulse,filename in [
                ('rule','lend',36,.75,'01-play-the-rule.wav'),
                ('treadle','return',84,.5,'02-play-the-treadle.wav')]:
            exchange=read_wav(ROOT/'rehearsal'/filename)
            bar_len=round(pulse*4*RATE)
            turn_len=12*RATE+bar_len
            assert len(exchange)==2*turn_len
            for turn in (0,turn_len):
                count=exchange[turn:turn+bar_len]
                active=np.any(np.abs(count)>250,axis=1)
                rises=np.flatnonzero(active&~np.r_[False,active[:-1]])
                clusters=rises[np.r_[True,np.diff(rises)>RATE*.2]]
                assert len(clusters)==4
                assert max(abs(clusters-np.arange(4)*pulse*RATE))<4
            complete=exchange[bar_len:turn_len].astype('int32')
            minus=exchange[turn_len+bar_len:].astype('int32')
            assert np.array_equal(complete,pcm[start*RATE:(start+12)*RATE])
            reference=generate(part,section,'solo',1,folder/'voice.wav').astype('int32')
            delta=complete-minus-reference
            assert not delta.any()
            assert np.max(np.abs(reference))>2000 and np.max(np.abs(minus))>2000
            singlet=generate(part,section,'minus',2,folder/'duo.wav')
            np.testing.assert_array_equal(singlet[:12*RATE],minus)
            np.testing.assert_array_equal(singlet[12*RATE:],minus)
            reports.append([filename,len(exchange)/RATE,4,round(pulse*1000),bar_len/RATE+6,
                            turn_len/RATE+bar_len/RATE+6,int(np.max(np.abs(delta)))])
        # Locate the scissors' actual re-entry from the decoded solo without score metadata.
        scissors=generate('scissors','reentry','solo',1,folder/'scissors.wav')
        first=np.flatnonzero(np.max(np.abs(scissors),axis=1)>100)[0]
        assert 4.875 <= first/RATE < 4.877
        assert not scissors[15*RATE:].any()
        found=read_wav(ROOT/'rehearsal/03-find-the-scissors.wav')
        assert len(found)==21*RATE
        np.testing.assert_array_equal(found[3*RATE:],scissors)
        counts=found[:3*RATE:18000]
        assert len(counts)==4
        # Full-length tail isolation: the last board stroke is the treadle only.
        whole=generate('treadle','whole','minus',1,folder/'full-minus.wav')
        assert len(whole)==len(pcm)
        assert np.array_equal(whole[:6*RATE],pcm[:6*RATE])
        assert np.max(np.abs(whole[round(119.25*RATE):]))==0
        args=[sys.executable,str(ROOT/'src/practice.py'),'--part','rule','--passage','lend',
              '--mode','exchange','--repeat','1','--output',str(folder/'invalid.wav')]
        rejected=subprocess.run(args,capture_output=True)
        assert rejected.returncode==2 and not (folder/'invalid.wav').exists()
    with (ROOT/'evidence/v3/practice-verification.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow(['file','seconds','count_beats','count_step_ms','pivot_take_1_s','pivot_take_2_s','solo_plus_minus_error_pcm'])
        writer.writerows(reports)
    print('Previews validated:',reports)
    print(f'Scissors re-entry at {24+first/RATE:.6f} s. Checked whole-piece closure, gapless repeat, invalid exchange.')
if __name__=='__main__':
    main()
