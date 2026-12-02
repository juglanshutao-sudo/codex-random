"""Run in the snapshot project with /usr/bin/python3, supplying the X.Org tar.xz."""
from pathlib import Path
from tempfile import TemporaryDirectory
import tarfile, sys, json, subprocess, hashlib
import freetype

def call(*args):
    return subprocess.run([sys.executable, '-B', 'glyph_ration.py', *args], capture_output=True)

with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    with tarfile.open(sys.argv[1], 'r:xz') as archive:
        for name in ('5x7.bdf', 'COPYING'):
            assert archive.extractfile('font-misc-misc-1.1.3/'+name).read() == (Path('examples') / name).read_bytes()
        font = folder / '9x15.bdf'
        font.write_bytes(archive.extractfile('font-misc-misc-1.1.3/9x15.bdf').read())
    face = freetype.Face(str(font))
    face.select_size(0)
    lines = ['ÅéΩ📚Å', '', ' fj猫W', 'Ż→Ą']
    copy = folder / 'copy.txt'
    copy.write_bytes(('\ufeff'+'\r\n'.join(lines)+'\r\n').encode())
    report, pbm = folder/'proof.json', folder/'proof.pbm'
    res = call('check', font, copy, '--size', '37x25', '--x', '-3', '--baseline', '5', '--step', '9', '--out', report, '--strict')
    assert res.returncode == 3, res.stderr
    data = json.loads(report.read_bytes())
    pixels = [0] * 25
    for i, line in enumerate(lines):
        union, pen = set(), -3
        entries = data['lines'][i]['entries']
        for j, char in enumerate(line):
            entry = entries[j]
            assert entry['pen_x'] == pen and entry['column'] == j+1
            gid = face.get_char_index(ord(char))
            if not gid:
                assert entry['status'] == 'missing'
                continue
            face.load_glyph(gid, freetype.FT_LOAD_RENDER)
            g, b = face.glyph, face.glyph.bitmap
            for y in range(b.rows):
                for x in range(b.width):
                    if b.buffer[y*b.pitch+x//8] & (128>>(x%8)):
                        union.add((pen+g.bitmap_left+x,5+9*i-g.bitmap_top+y))
            pen += g.advance.x // 64
        inside = {(x,y) for x,y in union if 0<=x<37 and 0<=y<25}
        assert data['lines'][i]['clipped']==len(union-inside) and data['lines'][i]['advance']==pen+3
        for x,y in inside:
            pixels[y] |= 1 << (39-x)
    expected = b'P4\n37 25\n'+b''.join(row.to_bytes(5,'big') for row in pixels)
    font.unlink()
    copy.unlink()
    assert call('show', report, '--pbm', pbm).returncode == 0 and pbm.read_bytes()==expected
    print('partial-byte PBM SHA-256', hashlib.sha256(expected).hexdigest())
    print('chars/covered/missing', data['chars'],data['covered'],data['missing'])
    print('advance/clipped', [(r['advance'],r['clipped']) for r in data['lines']])
    original_rows = list(data['rows_hex'])
    raw = bytearray.fromhex(original_rows[0])
    raw[0] ^= 128
    data['rows_hex'][0] = raw.hex()
    report.write_text(json.dumps(data,ensure_ascii=False))
    changed = call('show',report,'--pbm',pbm)
    print('one changed visible pixel, show exit',changed.returncode)
    if changed.returncode == 0:
        assert pbm.read_bytes()!=expected
    data['rows_hex'] = original_rows
    data['covered'] = data['chars']+7
    report.write_text(json.dumps(data,ensure_ascii=False))
    changed = call('show',report,'--pbm',pbm)
    print('impossible covered count, show exit',changed.returncode, changed.stdout.decode().splitlines()[:1])
