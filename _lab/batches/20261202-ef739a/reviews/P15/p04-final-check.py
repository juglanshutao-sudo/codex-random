"""Run from the P15 project directory; all generated artifacts are temporary."""
import array
import codecs
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import wave


def cli(source, opts, stdin=None):
    return subprocess.run([sys.executable, 'lantern_meter.py', str(source), *map(str, opts)],
                          input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


song = """@title 排练曲
@bpm 300
@meter S
+舍
# begin excerpt
@bpm 87
@meter .Sw
| +听 -云 -动
@bpm 163
@meter w
-收 +光
@bpm 60
@meter w
-舍
""".encode()

with TemporaryDirectory() as directory:
    d = Path(directory)
    score, track, source = (d/name for name in ("score.txt", "track.wav", "排练.lm"))
    opts = ['--score', score, '--wav', track]
    golden = None
    for bom in (b'', codecs.BOM_UTF8):
        data = bom + song
        source.write_bytes(data)
        for path in (source, '-'):
            res = cli(path, opts + ['--lines','2-3','--count-in','3'], data)
            assert res.returncode == 0, res.stderr
            value = (score.read_bytes(), track.read_bytes())
            if golden is None:
                golden = value
            assert value == golden
    print("plain/BOM × file/stdin: 4 byte-identical outputs")
    text = golden[0].decode()
    for line in ('Line 2 · source 8 · 87 BPM', 'Line 3 · source 11 · 163 BPM',
                 '2.069s  01 .  [breath]', '2.759s  02 S  +听',
                 '3.448s  03 w  -云 / -动','4.138s  01 w  -收 / +光'):
        assert line in text, (line, text)
    assert '舍' not in text and text.count('Line ') == 2
    print("score source numbers, excerpt, absolute onsets and labels matched")
    with wave.open(str(track)) as w:
        assert (w.getsampwidth(), w.getframerate(), w.getnchannels()) == (2,16000,1)
        samples = array.array('h', w.readframes(w.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    t = Fraction(0)
    for sign,bpm,divisor in [('+',87,1),('-',87,1),('-',87,1),('.',87,1),('+',87,1),
                             ('-',87,2),('-',87,2),('-',163,2),('+',163,2)]:
        start = round(t*16000)
        t += Fraction(60,bpm*divisor)
        end = round(t*16000)
        seg = samples[start:end]
        peak = max(map(abs,seg))
        assert peak == {'+':17019,'-':7767,'.':0}[sign]
        assert not any(seg[640:])
        if sign != '.':
            assert seg[0] == 0 and seg[1] != 0
        print(sign, start, end, peak)
    assert len(samples) == round(t*16000)
    res = cli(source, opts + ['--lines','3','--count-in','32','--bpm','240'])
    assert res.returncode == 0, res.stderr
    assert '8.000s  01 w  -收 / +光' in score.read_text()
    with wave.open(str(track)) as w:
        assert w.getnframes() == 132000
    print('single line, 32-beat override: 132000 frames, poem starts at 8.000s')
    saved = score.read_bytes(), track.read_bytes()
    for bad in (['--count-in','33'],['--count-in','-1'],['--lines','3-2'],['--lines','4-5']):
        res = cli(source, opts + bad)
        assert res.returncode == 2 and saved == (score.read_bytes(),track.read_bytes())
    print('4 invalid excerpts/counts preserved both destinations')
    res = cli('examples/night-ferry.lm', opts)
    assert res.returncode == 0
    assert score.read_bytes() == Path('evidence/night-ferry.txt').read_bytes()
    assert track.read_bytes() == Path('evidence/night-ferry.wav').read_bytes()
    digest = sha256(track.read_bytes()).hexdigest()
    assert digest == 'eaa239a06e5671c08cfa017e27ca747e50a209e4aff6e4aaa24a631f96fde6f9'
    print('default source WAV:', digest)
