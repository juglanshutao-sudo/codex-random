"""Independent MIDI readback and CLI exercise. Run from this directory."""
import copy
import json
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile
import wave
from fractions import Fraction
from itertools import accumulate

from score import row_forms, pairs

ROOT = Path(__file__).resolve().parent

def read_midi(path):
    raw = path.read_bytes()
    assert raw[:14] == b'MThd' + struct.pack('>IHHH', 6, 1, 3, 480)
    position, rows, tempo, finishes = 14, [[], []], None, []
    for track in range(3):
        assert raw[position:position+4] == b'MTrk'
        size = int.from_bytes(raw[position+4:position+8], 'big')
        position += 8
        body = iter(raw[position:position+size])
        position += size
        def number():
            answer = 0
            for octet in body:
                answer = 128*answer + (octet & 127)
                if octet < 128:
                    return answer
            raise ValueError('unterminated VLQ')
        tick, active = 0, {}
        while True:
            tick += number()
            status = next(body)
            if status == 255:
                typ = next(body)
                payload = bytes(next(body) for _ in range(number()))
                if typ == 81:
                    assert track == 0
                    tempo = int.from_bytes(payload, 'big')
                if typ == 47:
                    assert not active and next(body, None) is None
                    finishes.append(tick)
                    break
                continue
            family, ch = status >> 4, status & 15
            assert ch == track - 1
            pitch = next(body)
            if family == 12:
                continue
            velocity = next(body)
            if family == 9 and velocity:
                assert not active
                active[pitch] = tick
            else:
                assert family in (8, 9)
                rows[ch].append((pitch, active.pop(pitch), tick))
    assert position == len(raw)
    return rows, tempo, finishes

def oracle(original, name):
    index = int(name.lstrip('PRI'))
    line = [((original[0] - x) if 'I' in name else (x-original[0])) + index for x in original]
    result = [x % 12 for x in line]
    return result[::-1] if 'R' in name else result

def check_export(folder):
    score = json.loads((folder/'score.json').read_text())
    certificate = json.loads((folder/'certificate.json').read_text())
    voices, tempo, ends = read_midi(folder/'duet.mid')
    assert tempo == round(60_000_000 / score['bpm'])
    assert all(len(v) == 12 * len(score['sections']) for v in voices)
    assert len(certificate) == 2 * len(score['sections'])
    start = 0
    for i, section in enumerate(score['sections']):
        for half, beats in enumerate(section['half_beats']):
            readback = []
            proof = certificate[i*2+half]
            assert (proof['start'], proof['end']) == (start, start + beats * 480)
            for ch, voice in enumerate(['upper', 'lower']):
                h = half * 6
                offset = i*12 + h
                notes = voices[ch][offset:offset+6]
                pcs = [p % 12 for p, _, _ in notes]
                assert pcs == oracle(score['row'], section[voice])[h:h+6] == proof[voice+'_order']
                weights = section[voice+'_rhythm'][h:h+6]
                ticks = [start]
                for total in accumulate(weights):
                    exact = Fraction(beats * 480 * total, sum(weights))
                    ticks.append(start + int(exact + Fraction(1, 2)))
                lo, hi = section[voice+'_range']
                for j, (p,t,u) in enumerate(notes):
                    assert lo <= p <= hi and t == ticks[j] and t < u <= ticks[j+1]
                readback += pcs
            assert sorted(readback) == list(range(12)) == proof['aggregate']
            start += beats * 480
    assert ends == [start] * 3
    with wave.open(str(folder/'duet.wav')) as w:
        assert w.getparams()[:3] == (2,2,32000)
        assert w.getnframes() == round(start * tempo * 32000 / (480*1_000_000))
        assert any(w.readframes(w.getnframes()))
    return voices

def invoke(*args, success=True):
    run = subprocess.run([sys.executable, '-B', str(ROOT/'duet.py'), *map(str,args)],
                         capture_output=True, text=True)
    if success:
        assert run.returncode == 0, run.stderr
    else:
        assert run.returncode == 2 and 'Traceback' not in run.stderr, run.stderr
    return (run.stdout + run.stderr).strip()

def exercise():
    rng = random.Random(9873)
    sym = list(range(12))
    trials = [sym] + [rng.sample(sym, 12) for _ in range(12)]
    labels = [f'{family}{i}' for family in ('P','R','I','RI') for i in range(12)]
    for row in trials:
        forms = row_forms(row)
        for upper in labels:
            a = oracle(row, upper)
            expected = set()
            for other in labels:
                b = oracle(row, other)
                if all(sorted(a[h:h+6]+b[h:h+6]) == sym for h in (0,6)):
                    expected.add(other)
            found = pairs(forms, upper)
            assert {x for p in found for x in p['labels']} == expected
            assert len({tuple(p['pcs']) for p in found}) == len(found)
            assert all(p['trivial'] == (p['pcs']==a[::-1]) for p in found)
    print('oracle: 13 rows × 48 upper forms × 48 lower forms; duplicate aliases and reversal flags checked')
    original = ROOT/'examples'/'bridge.json'
    print(invoke('pairs', original, 1))
    with tempfile.TemporaryDirectory() as work:
        d = Path(work)
        a, b = d/'original', d/'variant'
        invoke('render', original, a)
        voices = check_export(a)
        print('MIDI decoded:', [[n[0] for n in ch] for ch in voices])
        for item in (ROOT/'examples'/'performance').iterdir():
            assert item.read_bytes() == (a/item.name).read_bytes()
        print('checked shipped output, channels, 4 hexachord boundaries, pitch ranges, tempo and WAV duration')
        invoke('render', a/'score.json', d/'reopened')
        for item in a.iterdir():
            assert item.read_bytes() == (d/'reopened'/item.name).read_bytes()
        print('reopened score: all four outputs byte-identical')
        changed = d/'locked.json'
        invoke('lock', original, 1, 'I9', changed)
        invoke('render', changed, b)
        other = check_export(b)
        assert voices[0] == other[0] and voices[1][:12] != other[1][:12]
        updated = json.loads(changed.read_text())
        updated['sections'][0]['upper_rhythm'][:6] = [5,1,1,1,1,1]
        changed.write_text(json.dumps(updated))
        invoke('render', changed, d/'rhythm')
        revised = check_export(d/'rhythm')
        assert [n[0] for n in other[0]] == [n[0] for n in revised[0]]
        assert other[0][:6] != revised[0][:6] and other[1] == revised[1]
        assert (b/'duet.wav').read_bytes() != (d/'rhythm'/'duet.wav').read_bytes()
        print('variant I9 and rhythm edit decoded; moved upper onsets:', [n[1] for n in revised[0][:6]])
        print('collision:', invoke('render', original, a, success=False))
        print('incompatible:', invoke('lock', original, 1, 'P2', d/'x', success=False))
        for key, value in [('row', [0]*12), ('row', [0,1]), ('upper_range',[70,73]), ('lower_rhythm',[1]*11)]:
            bad = copy.deepcopy(updated)
            if key == 'row':
                bad[key] = value
            else:
                bad['sections'][0][key] = value
            changed.write_text(json.dumps(bad))
            print('rejected:', invoke('render', changed, d/'bad', success=False))
            assert not (d/'bad').exists()

if __name__ == '__main__':
    exercise()
