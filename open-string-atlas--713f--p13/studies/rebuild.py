"""Repeat the reviewer's downgrade, user-file collision and competing rebuild."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
def run(score, out, check=True):
    return subprocess.run([sys.executable,'-B',str(root/'atlas.py'),str(score),'--out',str(out)],capture_output=True,text=True,check=check)


with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)/'work'
    src=root/'examples/crosswind.json'
    other=Path(tmp)/'unreachable.json'
    raw=json.loads(src.read_text())
    raw['tunings'][1]['strings']=['G6','D7','A7','E8']
    other.write_text(json.dumps(raw))
    run(src,dest)
    (dest/'user-notes.txt').write_text('KEEP')
    (dest/'tuning-5.wav').write_bytes(b'personal')
    # Force the pre-manifest upgrade path too.
    (dest/'.atlas-files.json').unlink()
    run(other,dest)
    assert not any(dest.glob('tuning-2*'))
    assert not json.loads((dest/'routes.json').read_text())['tunings'][1]['possible']
    assert (dest/'tuning-5.wav').read_bytes()==b'personal'
    assert (dest/'user-notes.txt').read_text()=='KEEP'
    print('V1 legacy directory → infeasible: stale WAV and two MusicXML parts removed; two user files preserved')
    run(src,dest)
    (dest/'tuning-2.wav').write_bytes(b'local edit')
    before={p.name:p.read_bytes() for p in dest.iterdir()}
    fail=run(other,dest,False)
    assert fail.returncode==2 and 'tuning-2.wav' in fail.stderr
    assert before=={p.name:p.read_bytes() for p in dest.iterdir()}
    print('Edited previous artifact: refused before mutation; every directory byte preserved')
    with tempfile.TemporaryDirectory() as collision:
        d=Path(collision)
        (d/'index.html').write_text('Personal home page')
        assert run(src,d,False).returncode==2
        assert list(d.iterdir())==[d/'index.html']
        assert (d/'index.html').read_text()=='Personal home page'
    print('Fresh output into unrelated index.html: file preserved')
    with tempfile.TemporaryDirectory() as concurrent:
        d=Path(concurrent)
        with ThreadPoolExecutor(2) as pool:
            jobs=[pool.submit(run,s,d) for s in (other,src)]
            for job in jobs:
                job.result()
        final=json.loads((d/'routes.json').read_text())['tunings'][1]['possible']
        assert all((d/p).exists()==final for p in ['tuning-2.wav','tuning-2-sound.musicxml','tuning-2-written.musicxml'])
    print('Two concurrent CLI writers: final media set agrees with the published routes')
