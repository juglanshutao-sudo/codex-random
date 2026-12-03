"""Replay the reviewed score. Decode MIDI and quantify each extremely short voice."""
import argparse
import json
from pathlib import Path
import struct
import sys
import tempfile
import wave

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from verify import check_export, invoke

def run(dest, expect_silent):
    original = json.loads((ROOT/'examples'/'bridge.json').read_text())
    original.update(row=list(range(12)), bpm=240)
    for section in original['sections']:
        section.update(upper='P0', lower='P6', half_beats=[1, 1])
        for voice in ['upper', 'lower']:
            section[voice+'_rhythm'] = [1,32,32,32,32,32]*2
            section[voice+'_range'] = [0,11]
    scorefile = dest/'edge.json'
    scorefile.write_text(json.dumps(original))
    bundle = dest/'edge'
    print(invoke('render', scorefile, bundle))
    voices = check_export(bundle)
    with wave.open(str(bundle/'duet.wav')) as f:
        frames = list(struct.iter_unpack('<hh', f.readframes(f.getnframes())))
    print('index onset_tick MIDI_pitches stereo_peak demixed_upper_peak demixed_lower_peak')
    for i in (0,6,12,18):
        tick = voices[0][i][1]
        start, end = [round(t * 32000 * .25 / 480) for t in (tick, voices[0][i+1][1])]
        head = frames[start:end]
        det = .93*.94-.48*.47
        peaks = [max(abs(.94*l-.47*r) / det for l,r in head),
                 max(abs(-.48*l+.93*r) / det for l,r in head)]
        pcmpeak = max(abs(s) for pair in head for s in pair)
        print(i, tick, [v[i][0] for v in voices], pcmpeak, *(round(n,2) for n in peaks))
        assert (pcmpeak == 0) if expect_silent else min(peaks)>100
    if not expect_silent:
        warnings = json.loads((bundle/'preview-limits.json').read_text())
        assert all(w['cycles'] < 1 and w['duration_ms'] > 0 for w in warnings)
        assert {(w['section'], w['voice']) for w in warnings} == {
            (s,v) for s in (1,2) for v in ('upper','lower')}
        print('sub-cycle notes', len(warnings), 'first', warnings[0])
    print('all MIDI, certificate and WAV boundaries checked')

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--expect-silent',action='store_true')
    p.add_argument('--keep',type=Path)
    a = p.parse_args()
    if a.keep:
        a.keep.mkdir()
        run(a.keep, a.expect_silent)
    else:
        with tempfile.TemporaryDirectory() as d:
            run(Path(d), a.expect_silent)
