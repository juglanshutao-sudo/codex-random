"""Read the documented 2D geometry subset of ImageJ 1.x ROI files."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import struct
import zipfile

MAX_ROI_BYTES = 8 * 1024 * 1024
MAX_SET_BYTES = 128 * 1024 * 1024


@dataclass(frozen=True)
class Region:
    member: str
    name: str
    kind: str
    points: tuple
    plane: tuple
    digest: str
    version: int

    @property
    def bounds(self):
        xs, ys = zip(*self.points)
        return min(xs), min(ys), max(xs), max(ys)


def imagej_coord(value):
    # ImageJ RoiDecoder.getShort() disambiguates wrapped coordinates this way.
    return value + 65536 if value < -5000 else value


def decode(data, member):
    if len(data) < 64 or data[:4] != b'Iout':
        raise ValueError(f'{member}: missing ImageJ ROI header')
    version = struct.unpack_from('>H', data, 4)[0]
    kind = data[6]
    if version < 200 or kind not in (0, 1):
        raise ValueError(f'{member}: unsupported version {version} or ROI type {kind}')
    top, left, bottom, right = map(imagej_coord, struct.unpack_from('>hhhh', data, 8))
    subtype, options = struct.unpack_from('>HH', data, 48)
    if subtype or struct.unpack_from('>i', data, 36)[0] or options & 129:
        raise ValueError(f'{member}: unsupported subtype, composite, spline or subpixel geometry')
    if kind == 1 and struct.unpack_from('>H', data, 54)[0]:
        raise ValueError(f'{member}: rounded rectangle unsupported')
    legacy_position, header2 = struct.unpack_from('>ii', data, 56)
    name = Path(member).stem
    plane = (legacy_position, 0, 0, 0)
    if header2:
        if header2 < 64 or header2 + 24 > len(data):
            raise ValueError(f'{member}: incomplete secondary header')
        c, z, t, offset, length = struct.unpack_from('>iiiii', data, header2 + 4)
        plane = (legacy_position, c, z, t)
        if offset or length:
            if offset < header2 + 24 or length < 0 or offset + length * 2 > len(data):
                raise ValueError(f'{member}: invalid name extent')
            try:
                name = data[offset:offset + length * 2].decode('utf-16-be') or name
            except UnicodeDecodeError as error:
                raise ValueError(f'{member}: invalid UTF-16 name') from error
    if min(plane) < 0:
        raise ValueError(f'{member}: negative plane position')
    if kind == 1:
        if right <= left or bottom <= top:
            raise ValueError(f'{member}: empty or reversed rectangle')
        points = ((left, top), (right, top), (right, bottom), (left, bottom))
    else:
        n = struct.unpack_from('>H', data, 16)[0] or struct.unpack_from('>i', data, 18)[0]
        if n < 3 or 64 + 4 * n > (header2 or len(data)):
            raise ValueError(f'{member}: truncated polygon or fewer than three vertices')
        xs = struct.unpack_from(f'>{n}h', data, 64)
        ys = struct.unpack_from(f'>{n}h', data, 64 + 2 * n)
        points = tuple((left + max(0, imagej_coord(x)), top + max(0, imagej_coord(y)))
                       for x, y in zip(xs, ys))
    return Region(member, name, 'rectangle' if kind else 'polygon', points, plane,
                  sha256(data).hexdigest(), version)


def read_regions(path):
    if path.suffix.lower() == '.roi':
        if path.stat().st_size > MAX_ROI_BYTES:
            raise ValueError('ROI exceeds 8 MiB input limit')
        return [decode(path.read_bytes(), path.name)]
    if path.suffix.lower() != '.zip':
        raise ValueError('input must be an ImageJ .roi or ROI Manager .zip')
    with zipfile.ZipFile(path) as archive:
        members = [info for info in archive.infolist()
                   if not info.is_dir() and info.filename.lower().endswith('.roi')]
        if not members:
            raise ValueError('archive contains no .roi members')
        if (len(members) > 65535 or any(m.file_size > MAX_ROI_BYTES for m in members)
                or sum(m.file_size for m in members) > MAX_SET_BYTES):
            raise ValueError('ROI set exceeds count or size limit')
        regions = [decode(archive.read(info), info.filename) for info in members]
    if len({r.plane for r in regions}) != 1:
        raise ValueError('mixed stack/channel/slice/frame positions; supply a single plane')
    return regions
