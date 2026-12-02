"""Exercise the public camera CLI from an unrelated current directory."""
import csv
import hashlib
import shutil
import struct
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def run(*args, ok=True):
    result = subprocess.run([sys.executable, str(ROOT/'shoot.py'), *map(str,args)],
                            cwd=ROOT.parent, capture_output=True, text=True)
    assert (result.returncode == 0) == ok, (result.stdout, result.stderr)
    return (result.stdout or result.stderr).strip()


def table(path):
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def check_preview(out, fps):
    rows = table(out/'ledger.csv')
    data = (out/'preview.png').read_bytes()
    pos, delays = 8, []
    while pos < len(data):
        size, tag = struct.unpack_from('>I4s', data, pos)
        if tag == b'fcTL':
            num, den = struct.unpack_from('>HH', data, pos + 28)
            delays.append(Fraction(num, den))
        pos += size + 12
    assert delays == [Fraction(1,fps)] * len(rows)
    with Image.open(out/'preview.png') as animation:
        assert animation.n_frames == len(rows)
        assert animation.info['loop'] == 0
        for i, row in enumerate(rows):
            animation.seek(i)
            with Image.open(out/'frames'/f'{i+1:05}.png') as frame:
                raw = frame.convert('RGBA').tobytes()
                assert raw == animation.convert('RGBA').tobytes()
                assert hashlib.sha256(raw).hexdigest() == row['rgba_sha256']
            assert Fraction(row['start_s']) == Fraction(i,fps)
            assert Fraction(row['end_s']) == Fraction(i+1,fps)
    return rows


def replay(temp):
    shot = temp/'moved'/'潮间信号'
    shutil.copytree(ROOT/'demo',shot)
    first, second = temp/'first', temp/'second'
    print(run('check',shot))
    run('render',shot,first)
    rows = check_preview(first,12)
    print('32 decoded frames match RGBA sequence and ledger; fcTL delays all 1/12; loop = infinite')
    run('render',shot,second)
    assert (first/'preview.png').read_bytes() == (second/'preview.png').read_bytes()
    print('two independent CLI runs produced identical preview bytes')
    original = (shot/'sheet.csv').read_text()
    changed = original.replace('5,.,lamp1,', '5,.,-,')
    assert original != changed
    (shot/'sheet.csv').write_text(changed)
    run('render',shot,temp/'recut')
    recut = check_preview(temp/'recut',12)
    diff = [i+1 for i,(a,b) in enumerate(zip(rows,recut)) if a['rgba_sha256'] != b['rgba_sha256']]
    assert diff == [5,6], diff
    print('reopened shortened light cue; changed pixels on frames',diff)
    (shot/'sheet.csv').write_text(changed.replace('harbor', 'missing',1))
    error = run('render',shot,temp/'bad',ok=False)
    assert '第 1 格 port 层' in error and not (temp/'bad').exists()
    (shot/'sheet.csv').write_text(original)
    assert '已存在' in run('render',shot,first,ok=False)
    print('missing cel reported frame and layer; failed render left no partial output; existing output protected')
    (shot/'shot.json').write_text('{"version":1,"size":[2,1],"fps":24,"layers":["A","B"]}')
    for name,pixel in [('under',(220,60,0,128)),('over',(0,20,200,128))]:
        Image.new('RGBA',(2,1),pixel).save(shot/'cels'/f'{name}.png')
    (shot/'sheet.csv').write_text('frame,A,B,note\n1,under,over,test\n2,-,.,\n3,.,-,\n4,.,.,\n')
    run('render',shot,temp/'alpha')
    check_preview(temp/'alpha',24)
    pixels=[]
    for i in range(1,5):
        with Image.open(temp/'alpha'/'frames'/f'{i:05}.png') as im:
            pixels.append(im.getpixel((0,0)))
    assert pixels == [(73,33,134,192),(0,20,200,128),(0,0,0,0),(0,0,0,0)],pixels
    print('source-over, clear and hold after clear RGBA:', pixels)
    print('PASS')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        replay(Path(d))
