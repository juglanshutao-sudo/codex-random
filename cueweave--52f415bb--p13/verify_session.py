"""Replay exported projects, inject an invalid request, recover and compare outputs."""
import csv
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parent


def run(score, requests, output):
    return subprocess.run([sys.executable, '-B', str(ROOT/'cueweave.py'), str(score),
                           str(requests), str(output)], text=True, capture_output=True)


def main():
    print('Python',platform.python_version(),platform.machine(),platform.system())
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        work = Path(tmp)
        for name in ('early','late','rush'):
            saved = ROOT/'demo'/name
            out = work/name
            replay = run(saved/'score.json',saved/'requests.json',out)
            assert replay.returncode == 0, replay.stderr
            print(name)
            print(replay.stdout.splitlines()[:-1])
            for item in sorted(saved.iterdir()):
                assert item.read_bytes()==(out/item.name).read_bytes(),item.name
            with wave.open(str(out/'preview.wav')) as audio:
                print('frames',audio.getnframes(),'rate',audio.getframerate(),'channels',audio.getnchannels())
            print('paired files',len(list(saved.iterdir())),'audio SHA-256',
                  hashlib.sha256((out/'preview.wav').read_bytes()).hexdigest())
        scratch = work/'trace.json'
        scratch.write_text('{"end":8,"requests":[[2,"nowhere"]]}')
        out = work/'repair'
        bad = run(saved/'score.json',scratch,out)
        print('invalid trace:',bad.returncode,bad.stderr.strip(),'; output exists:',out.exists())
        assert bad.returncode==2 and not out.exists()
        scratch.write_text('{"end":8,"requests":[[2,"approach"]]}')
        fixed = run(saved/'score.json',scratch,out)
        assert fixed.returncode == 0, fixed.stderr
        print('corrected trace: exit',fixed.returncode,'notes',sum(1 for _ in csv.DictReader((out/'notes.csv').open())))
        original = (out/'preview.wav').read_bytes()
        again = run(saved/'score.json',scratch,out)
        assert again.returncode==2 and (out/'preview.wav').read_bytes()==original
        print('existing export refused; original audio SHA-256',hashlib.sha256(original).hexdigest())


if __name__=='__main__':
    main()
