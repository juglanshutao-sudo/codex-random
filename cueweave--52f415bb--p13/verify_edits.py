"""Run three sequential edits via user-facing commands and inspect actual samples."""
from array import array
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

ROOT=Path(__file__).resolve().parent


def cli(script,*arguments,expected=0):
    result=subprocess.run([sys.executable,'-B',str(ROOT/script),*map(str,arguments)],
                          text=True,capture_output=True)
    assert result.returncode==expected,(result.returncode,result.stderr)
    return result.stdout if not expected else result.stderr


def samples(path):
    with wave.open(str(path),'rb') as stream:
        return array('h',stream.readframes(stream.getnframes()))


def main():
    with tempfile.TemporaryDirectory() as scratch:
        tmp=Path(scratch)
        a,b,c=[tmp/key for key in 'abc']
        saved=ROOT/'demo/early'
        cli('cueweave.py',saved/'score.json',saved/'requests.json',a)
        print('A reopened from saved early export')
        new_trace=json.loads((a/'requests.json').read_text())
        new_trace['requests'][0][0]='11/4'
        (a/'requests.json').write_text(json.dumps(new_trace))
        stale=cli('rehearsal.py','explain',a,'R1',expected=2)
        assert 'differs from replay' in stale
        print('Unrendered request edit refused:', 'differs from replay' in stale)
        cli('cueweave.py',a/'score.json',a/'requests.json',b)
        why=json.loads(cli('rehearsal.py','explain',b,'R1'))
        plan=why['plans'][0]
        print('B R1 deadline',plan['latest_request_for_first_gate'],'shortfall',plan['shortfall'],'entry',plan['enter'])
        assert plan['shortfall']=='1/4'
        # Restore A to its saved input so the first listening comparison is against the original recording.
        (a/'requests.json').write_bytes((saved/'requests.json').read_bytes())
        cli('rehearsal.py','compare',a,b,tmp/'ab')
        assert (tmp/'ab/audition.wav').read_bytes()==(ROOT/'demo/early-late/audition.wav').read_bytes()
        assert (tmp/'ab/alignment.json').read_bytes()==(ROOT/'demo/early-late/alignment.json').read_bytes()
        old_score=json.loads((b/'score.json').read_text())
        old_score['sections']['approach']['notes'][0][4]=20
        edited=tmp/'edited-score.json'
        edited.write_text(json.dumps(old_score))
        cli('cueweave.py',edited,b/'requests.json',c)
        assert (b/'decisions.json').read_bytes()==(c/'decisions.json').read_bytes()
        cli('rehearsal.py','compare',b,c,tmp/'bc')
        b_pcm,c_pcm=(samples(f/'preview.wav') for f in (b,c))
        diff=[i for i,(x,y) in enumerate(zip(b_pcm,c_pcm)) if x!=y]
        bc=json.loads((tmp/'bc/alignment.json').read_text())
        assert bc['first_pcm_change']['frame']==diff[0]
        assert bc['shared_changed_frames']==len(diff)
        assert 52000<=min(diff)<=max(diff)<56000
        assert bc['left']['gain']==bc['right']['gain']
        print('C one pickup gain edit; decision bytes identical; first/last changed frame:',min(diff),max(diff))
        print('B/C changed samples:',len(diff),'of',len(b_pcm),'in expected half-open interval [52000,56000)')
        # Reopen the second-generation edit, replay all outputs, and verify the stereo witness independently.
        d=tmp/'d'
        cli('cueweave.py',c/'score.json',c/'requests.json',d)
        assert all(item.read_bytes()==(d/item.name).read_bytes() for item in c.iterdir())
        stereo=samples(tmp/'bc/audition.wav')
        assert stereo[0::2]==b_pcm and stereo[1::2]==c_pcm
        print('C reopened: six files identical; B/C left and right source PCM both exact')
        print('A/B listening pair and JSON exactly match published example')


if __name__=='__main__':
    main()
