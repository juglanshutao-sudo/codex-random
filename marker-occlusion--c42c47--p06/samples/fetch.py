"""Fetch just one public ZIP member, verifying the byte range and ZIP CRC."""
import argparse
from pathlib import Path
import hashlib
import io
import struct
import tempfile
from urllib.request import Request, urlopen
import zipfile
import zlib

import ezc3d
import numpy as np

URL = 'https://ndownloader.figshare.com/files/68193898'
NAME = 'WBDSc3d/WBDS01walkO01C.c3d'
LABELS = ['R.ASIS', 'L.ASIS', 'R.PSIS', 'L.PSIS']
SIZE = 817730490


def chunk(start, end):
    request = Request(f'{URL}?slice={start}-{end}', headers={'Range': f'bytes={start}-{end}'})
    with urlopen(request, timeout=30) as result:
        if result.getheader('Content-Range') != f'bytes {start}-{end}/{SIZE}':
            raise ValueError('Unexpected archive range or changed release')
        return result.read()


def source(member):
    tail = chunk(SIZE - 200000, SIZE - 1)
    with zipfile.ZipFile(io.BytesIO(tail)) as archive:
        info = archive.getinfo(member)
    # zipfile expresses offsets relative to this in-memory suffix.
    offset = info.header_offset + SIZE - len(tail)
    header = chunk(offset, offset + 29)
    name_len, extra_len = struct.unpack_from('<HH', header, 26)
    start = offset + 30 + name_len + extra_len
    raw = zlib.decompress(chunk(start, start + info.compress_size - 1), -15)
    assert zlib.crc32(raw) == info.CRC
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--subject', choices=['01','02'], default='01')
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    member = NAME.replace('WBDS01', f'WBDS{args.subject}')
    names = ['pelvis.c3d','masked.c3d'] if args.subject == '01' else ['pelvis02.c3d']
    paths = [args.out / name for name in names]
    if any(p.exists() for p in paths):
        raise SystemExit('Existing sample. Copy script to a new directory to rebuild.')
    with tempfile.TemporaryDirectory() as tmp:
        original = Path(tmp) / 'original.c3d'
        original.write_bytes(source(member))
        print('trial SHA256', hashlib.sha256(original.read_bytes()).hexdigest())
        trial = ezc3d.c3d(str(original))
    group = trial['parameters']['POINT']
    labels = [s.strip() for s in group['LABELS']['value']]
    indexes = [labels.index(s) for s in LABELS]
    points = trial['data']['points'][:, indexes]
    res = trial['data']['meta_points']['residuals'][:, indexes]
    valid = np.isfinite(points[:3]).all(axis=(0,1)) & (res[0] >= 0).all(axis=0)
    runs = np.where(np.diff(np.r_[False,valid,False]))[0].reshape(-1,2)
    print('rate, unit, frame bounds, valid runs:',group['RATE']['value'],group['UNITS']['value'],trial['header']['points'],runs)
    a,b = max(runs, key=lambda r:r[1]-r[0])
    end = min(b, a+480)
    for path in paths:
        data = ezc3d.c3d()
        data['parameters']['POINT']['RATE']['value'] = group['RATE']['value']
        data['parameters']['POINT']['UNITS']['value'] = group['UNITS']['value']
        data['parameters']['POINT']['LABELS']['value'] = LABELS
        data['header']['points']['first_frame'] = int(trial['header']['points']['first_frame'] + a)
        data['data']['points'] = points[:,:,a:end].copy()
        data['data']['meta_points']['residuals'] = res[:,:,a:end].copy()
        if path.name == 'masked.c3d':
            data['data']['meta_points']['residuals'][0,0,80:95] = -1
            data['data']['meta_points']['residuals'][0,0,295:310] = -1
            data['data']['meta_points']['residuals'][0,0,125:130] = -1
            data['data']['meta_points']['residuals'][0,1,125:130] = -1
        data.write(str(path))
    print('source offsets',a,end-1)

if __name__ == '__main__':
    main()
