"""Verify decoded recordings, control stimuli, score replay and invalid-input boundaries."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parent
R = ROOT/'release'
RATE = 24000


def decode(path):
    metadata = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams'][0]
    assert (metadata['codec_name'], int(metadata['sample_rate']), metadata['channels'], int(metadata['bits_per_raw_sample'])) == ('flac', RATE, 2, 16)
    raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-f','s16le','-'])
    data = np.frombuffer(raw,'<i2').reshape(-1,2).astype(np.int32)
    assert len(data) and 0 < np.max(np.abs(data)) < 32767
    return data


def read_table(name):
    with (R/name).open() as handle:
        return list(csv.DictReader(handle))


def main():
    rows = read_table('events.csv')
    cues = read_table('cues.csv')
    audio = {path.stem:decode(path) for path in R.rglob('*.flac')}
    mix = audio['one-ear-two-lines']
    score = json.loads((ROOT/'score.json').read_text())
    assert np.array_equal(mix, audio['stem-a'] + audio['stem-b'])
    assert not np.array_equal(mix[:,0], mix[:,1])
    cue = next(c for c in cues if c['phrase'] == score['control_phrase'])
    excerpt = mix[int(cue['start_frame']):int(cue['end_frame'])]
    assert np.array_equal(excerpt, audio['fast-12'])
    assert np.array_equal(excerpt, audio['fast-a'] + audio['fast-b'])
    for a,b,c in zip(rows[::3],rows[1::3],rows[2::3],strict=True):
        assert [a['stream'],b['stream'],c['stream']] == ['a','b','a']
        step = int(a['slot_frames'])
        assert int(c['onset_frame']) - int(b['onset_frame']) == int(b['onset_frame']) - int(a['onset_frame']) == step
    measurements = []
    for speed,step in [('fast',2880),('slow',3840)]:
        near = audio[f'{speed}-02'].reshape(-1,4,step,2)
        far = audio[f'{speed}-12'].reshape(-1,4,step,2)
        assert len(near)*4*step == 184320
        assert np.array_equal(near[:,[0,2,3]], far[:,[0,2,3]])
        assert not np.any(near[:,3]) and not np.any(far[:,3])
        for gap,card in [(2,near),(12,far)]:
            assert np.array_equal(card[:,:,:,0],card[:,:,:,1])
            for slot in (0,1,2):
                assert np.any(card[0,slot,:1872]) and not np.any(card[:,slot,1872:])
            observed = [int(np.argmax(np.abs(np.fft.rfft(card[0,s,:,0], RATE)))) for s in (0,1)]
            assert abs(observed[0]-220) <= 1 and abs(observed[1] - 220*2**(gap/12)) < 2
            active = card[0,1,:1872,0].astype(float)
            measurements.append(dict(speed=speed, gap=gap, measured_hz=observed, cycles=len(card), active_B_rms_dbfs=round(float(20*np.log10(np.sqrt(np.mean(active**2))/32768)),4)))
    with TemporaryDirectory(dir=ROOT) as temporary:
        tmp = Path(temporary)
        cmd = [sys.executable,str(ROOT/'render.py'),'--out',str(tmp/'repeat')]
        subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL)
        for path in R.rglob('*'):
            if path.is_file():
                assert path.read_bytes() == (tmp/'repeat'/path.relative_to(R)).read_bytes()
        existing = subprocess.run(cmd,capture_output=True)
        assert existing.returncode == 2 and b'output path exists' in existing.stderr
        score['movements'][0]['phrases'][0]['slot_ms'][1] = 0
        bad = tmp/'bad.json'
        bad.write_text(json.dumps(score))
        bad_call = subprocess.run([sys.executable,str(ROOT/'render.py'),'--out',str(tmp/'failed'),'--score',str(bad)],capture_output=True)
        assert bad_call.returncode == 2 and b'slot_ms' in bad_call.stderr and not (tmp/'failed').exists()
    print(json.dumps(dict(decoded_files=len(audio), sample_rate=RATE, samples=len(mix), duration_s=len(mix)/RATE, attacks=len(rows), peak=int(abs(mix).max()), pcm_sha256=hashlib.sha256(mix.astype('<i2').tobytes()).hexdigest(), residual_peak=0, rerender_identical=True, invalid_slot_rejected=True, overwrite_rejected=True, measured=measurements),indent=2))


if __name__ == '__main__':
    main()
