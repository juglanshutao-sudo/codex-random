"""Exercise the documented entry points on bundled evidence."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import wave

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / 'demo'


def run(*args, code=0):
    result = subprocess.run([sys.executable, str(ROOT/'patch.py'), *args],
                            capture_output=True, text=True,
                            env=dict(os.environ, OPENBLAS_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1'))
    assert result.returncode == code, (result.returncode, result.stdout, result.stderr)
    return result


def main():
    with (ROOT/'evidence/splits.csv').open() as handle:
        groups = {}
        for row in csv.DictReader(handle):
            params = tuple(row[k] for k in ('attack_ms','release_ms','cutoff_hz'))
            assert groups.setdefault(params,row['split']) == row['split']
    assert len(groups) == 660
    report = json.loads((ROOT/'evidence/metrics.json').read_text())
    for k, mae in report['test_mae_all_ungated'].items():
        assert mae < report['baseline_mae_all'][k]
    assert report['coverage'] >= .90
    print('660 unique preset triples with disjoint train/calibration/test membership.')
    print('All three held-out MAEs improve on the training median; coverage exceeds 90%.')
    with tempfile.TemporaryDirectory(dir=ROOT) as work:
        work = Path(work)
        start = time.perf_counter()
        run('match',DEMO/'target.wav',work/'match')
        cold = time.perf_counter()-start
        # A stored target is real PCM on disk and goes through the same CLI as a user's file.
        assert (work/'match/reconstruction.wav').read_bytes() == (DEMO/'reconstruction.wav').read_bytes()
        run('render',work/'match/preset.json',work/'render.wav')
        assert (work/'render.wav').read_bytes() == (DEMO/'reconstruction.wav').read_bytes()
        edited = json.loads((work/'match/preset.json').read_text())
        edited['cutoff_hz'] = 400
        (work/'edit.json').write_text(json.dumps(edited))
        run('render',work/'edit.json',work/'edit.wav')
        assert (work/'edit.wav').read_bytes() != (work/'render.wav').read_bytes()
        edited["phase_rad"] = 1e308
        (work/"huge-phase.json").write_text(json.dumps(edited))
        response = run("render", work/"huge-phase.json", work/"huge-phase.wav")
        assert "Warning" not in response.stderr
        with wave.open(str(work/"huge-phase.wav")) as stream:
            assert any(stream.readframes(stream.getnframes()))
        print(f'PCM target → saved controls → byte-identical reconstruction; edit changes samples. Cold match {cold*1000:.1f} ms.')
        for challenge in ('ambiguous_sine','chord','noise','long_attack','silence'):
            out = work/challenge
            run('match',DEMO/(challenge+'.wav'),out,code=3)
            assert [p.name for p in out.iterdir()] == ['report.json']
            assert json.loads((out/'report.json').read_text())['reasons']
        print('Five counterexample files abstain with reasons and no usable preset.')
        run('match',DEMO/'target.wav',work/'match',code=1)
        (work/'bad.wav').write_bytes(b'bad')
        run('match',work/'bad.wav',work/'bad',code=1)
        assert not (work/'bad').exists()
        with wave.open(str(DEMO/'listen-A-then-B.wav')) as ab:
            assert (ab.getframerate(),ab.getnchannels(),ab.getsampwidth(),ab.getnframes()) == (12000,1,2,21600)
        print('Malformed input and output collision rejected. A/B WAV is 1.8 seconds.')
    print('PASS')


if __name__ == '__main__':
    main()
