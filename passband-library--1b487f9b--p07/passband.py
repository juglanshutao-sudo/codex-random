"""ENVI spectral-library resampling. All internal wavelengths are nanometres."""
import argparse
import csv
import json
import math
import struct
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from response_curve import read_curves


@dataclass(frozen=True)
class Band:
    name: str
    center: Fraction
    width: Fraction

    def __post_init__(self):
        for field in ('center', 'width'):
            value = getattr(self, field)
            exact = value if isinstance(value, Fraction) else Fraction(str(value))
            object.__setattr__(self, field, exact)
        for x in (self.center, self.width):
            if not math.isfinite(x) or x <= 0:
                raise ValueError('中心与 FWHM 必须为有限正数')
        if not (0 <= self.left < self.right < math.inf):
            raise ValueError('通带区间不可表示或超出物理轴')

    mass_key = 'gaussian_mass'

    @property
    def support(self):
        return [(self.left, self.right)]

    @property
    def support_length(self):
        return self.width

    def mass(self, lo, hi):
        return gaussian_mass(self, lo, hi)

    def describe(self):
        return {'center_nm': float(self.center), 'fwhm_nm': float(self.width)}

    @property
    def left(self):
        return self.center - self.width / 2

    @property
    def right(self):
        return self.center + self.width / 2


def factor(unit):
    unit = unit.strip().lower().replace('μ', 'u').replace('µ', 'u')
    if unit in ('nm', 'nanometer', 'nanometers', 'nanometre', 'nanometres'):
        return 1
    if unit in ('um', 'micrometer', 'micrometers', 'micron', 'microns', 'micrometres'):
        return 1000
    raise ValueError(f'波长单位不受支持 {unit!r}')


def read_header(path):
    lines = iter(path.read_text(encoding='utf-8-sig').splitlines())
    if next(lines, '').strip().upper() != 'ENVI':
        raise ValueError('缺少 ENVI 首行')
    fields = {}
    for line in lines:
        line = line.strip()
        if not line or line.startswith(';'):
            continue
        key, sep, value = line.partition('=')
        key, value = key.strip().lower(), value.strip()
        if not sep or not key or key in fields:
            raise ValueError(f'无效或重复的头字段 {line!r}')
        if value.startswith('{'):
            while not value.endswith('}'):
                tail = next(lines, None)
                if tail is None:
                    raise ValueError(f'头字段 {key} 缺少右花括号')
                value += ' ' + tail.strip()
            value = value[1:-1].strip()
        fields[key] = value
    return fields


def values(field, count, cast, label):
    result = [cast(x.strip()) for x in field.split(',')]
    if len(result) != count:
        raise ValueError(f'{label} 数量 {len(result)} 与所需 {count} 不符')
    return result


def read_band_table(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        columns = ['name', 'center', 'fwhm', 'unit']
        if not reader.fieldnames or sorted(reader.fieldnames) != sorted(columns):
            raise ValueError('通带 CSV 必须有 name,center,fwhm,unit 四列')
        bands = []
        for i, row in enumerate(reader, 2):
            if None in row or any(not row[k] or not row[k].strip() for k in columns):
                raise ValueError(f'CSV 第 {i} 行有空值或多余列')
            scale = factor(row['unit'])
            bands.append(Band(row['name'].strip(), Fraction(row['center']) * scale,
                              Fraction(row['fwhm']) * scale))
    if not bands or len({b.name for b in bands}) != len(bands):
        raise ValueError('通带表为空或名称重复')
    return bands


@dataclass
class Library:
    bands: list
    names: list
    rows: list
    good: list
    ignore: float | None
    scale: float


def read_library(header, binary=None, band_table=None):
    h = read_header(header)
    if h['file type'].lower() != 'envi spectral library' or int(h['bands']) != 1:
        raise ValueError('需要 bands=1 的 ENVI Spectral Library')
    if h['interleave'].lower() not in ('bsq', 'bil', 'bip'):
        raise ValueError('未知交错类型')
    samples, lines = int(h['samples']), int(h['lines'])
    offset = int(h.get('header offset', 0))
    if samples <= 0 or lines <= 0 or offset < 0:
        raise ValueError('无效的谱库尺寸或偏移')
    dtype = {'4': 'f', '5': 'd'}.get(h['data type'])
    endian = {'0': '<', '1': '>'}.get(h['byte order'])
    if dtype is None or endian is None:
        raise ValueError('仅接受类型 4/5 和端序 0/1')
    scale = factor(h['wavelength units'])
    centers = [x * scale for x in values(h['wavelength'], samples, Fraction, 'wavelength')]
    if any(a >= b for a, b in zip(centers, centers[1:])):
        raise ValueError('源中心波长须严格递增')
    if band_table:
        bands = read_band_table(band_table)
        if len(bands) != samples or any(not math.isclose(b.center, c, rel_tol=1e-10)
                                        for b, c in zip(bands, centers)):
            raise ValueError('外部通带表未与源中心逐列对齐')
        bands = [Band(b.name, c, b.width) for b, c in zip(bands, centers)]
    else:
        widths = values(h['fwhm'], samples, Fraction, 'fwhm')
        bands = [Band(str(i), c, w * scale) for i, (c, w) in enumerate(zip(centers, widths), 1)]
    good = values(h['bbl'], samples, int, 'bbl') if 'bbl' in h else [1] * samples
    if any(x not in (0, 1) for x in good):
        raise ValueError('bbl 仅可使用 0/1')
    names = values(h['spectra names'], lines, str, 'spectra names') if 'spectra names' in h else [f'row-{i + 1}' for i in range(lines)]
    if binary is None:
        binary = header.with_suffix('') if header.stem.lower().endswith('.sli') else header.with_suffix('.sli')
    one_row = struct.Struct(f'{endian}{samples}{dtype}')
    if binary.stat().st_size != offset + lines * one_row.size:
        raise ValueError('二进制字节数与头声明不符，检查行列数、偏移或配对文件')
    with binary.open('rb') as data:
        data.seek(offset)
        rows = [one_row.unpack(data.read(one_row.size)) for _ in range(lines)]
    ignore = None
    if 'data ignore value' in h:
        ignore = struct.unpack(dtype, struct.pack(dtype, float(h['data ignore value'])))[0]
    reflectance_scale = float(h.get('reflectance scale factor', 1))
    if not math.isfinite(reflectance_scale) or reflectance_scale <= 0:
        raise ValueError('reflectance scale factor 须为有限正数')
    return Library(bands, names, rows, good, ignore, reflectance_scale)


def gaussian_mass(band, lo, hi):
    # Subtract exact decimal endpoints before converting relative positions to floats.
    span = float((hi - lo) / band.width)
    midpoint = float(((lo + hi) / 2 - band.center) / band.width)
    alpha = 2 * math.sqrt(math.log(2))
    if span < 1e-7:
        # The midpoint expansion avoids subtracting two almost equal erf values.
        # Its relative truncation error is O(span**2) inside the target FWHM.
        return alpha / math.sqrt(math.pi) * span * math.exp(-(alpha * midpoint) ** 2)
    a = float((lo - band.center) / band.width) * alpha
    b = float((hi - band.center) / band.width) * alpha
    return (math.erf(b) - math.erf(a)) / 2


def union(intervals):
    merged = []
    for lo, hi in sorted(intervals):
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(hi, merged[-1][1]))
        else:
            merged.append((lo, hi))
    return merged


def coverage(intervals, dst):
    segments = union(intervals)
    return {'length_fraction': float(sum((b - a) for a, b in segments) / dst.support_length),
            'response_fraction': math.fsum(dst.mass(a, b) for a, b in segments)
                                 / math.fsum(dst.mass(a, b) for a, b in dst.support)}


def overlaps(src, dst):
    result = []
    for index, band in enumerate(src):
        for left, right in dst.support:
            a, b = max(band.left, left), min(band.right, right)
            if b > a:
                mass = dst.mass(a, b)
                if mass <= 0:
                    raise ValueError('相交响应小于浮点表示范围')
                result.append((index, a, b, mass))
    return result


def evaluate(lib, row, dst, matches, nominal):
    entries, usable = [], []
    for i, a, b, mass in matches:
        raw = row[i]
        if not lib.good[i]:
            reason = 'bad_band'
        elif not math.isfinite(raw) or raw == lib.ignore:
            reason = 'missing_value'
        else:
            reason = None
        entries.append({'source_band': i + 1, 'interval_nm': [a, b], dst.mass_key: mass,
                        'value': raw / lib.scale if reason is None else None,
                        'excluded': reason, 'weight': 0.0, 'contribution': 0.0})
        if reason is None:
            usable.append(entries[-1])
    weighted_mass = math.fsum(e[dst.mass_key] for e in usable)
    for e in usable:
        e['weight'] = e[dst.mass_key] / weighted_mass
        e['contribution'] = e['weight'] * e['value']
    segments = union(e['interval_nm'] for e in usable)
    for entry in entries:
        entry['interval_nm'] = [float(endpoint) for endpoint in entry['interval_nm']]
    status = 'no_overlap' if not matches else 'no_valid_data'
    if usable:
        status = 'full' if segments == dst.support else 'partial'
    return {'band': dst.name, **dst.describe(),
            'value': math.fsum(e['contribution'] for e in usable) if usable else None,
            'status': status, 'nominal': nominal, 'valid': coverage(segments, dst), 'sources': entries}


def run(header, targets=None, binary=None, source_bands=None, responses=None):
    if (targets is None) == (responses is None):
        raise ValueError('请选择目标 FWHM 表或 --response-curves 之一')
    library = read_library(header, binary, source_bands)
    plans = []
    models = read_curves(responses, factor) if responses else read_band_table(targets)
    for target in models:
        matches = overlaps(library.bands, target)
        nominal = coverage(((a, b) for _, a, b, _ in matches), target)
        plans.append((target, matches, nominal))
    spectra = [{'row': i, 'name': name, 'bands': [evaluate(library, row, *p) for p in plans]}
               for i, (name, row) in enumerate(zip(library.names, library.rows), 1)]
    return {'model': 'piecewise-linear-response' if responses else 'gaussian-fwhm', 'reflectance_scale_factor': library.scale,
            'source_bands': [{'index': i, 'name': b.name, 'center_nm': float(b.center), 'fwhm_nm': float(b.width),
                              'good': bool(ok)} for i, (b, ok) in enumerate(zip(library.bands, library.good), 1)],
            'spectra': spectra}


def main():
    parser = argparse.ArgumentParser(description='将 ENVI 谱库投到传感器通带并报告逐带覆盖及贡献。标准输出为 UTF-8 JSON。')
    parser.add_argument('header', type=Path, help='ENVI 光谱库 .hdr')
    parser.add_argument('targets', type=Path, nargs='?', help='目标通带 CSV')
    parser.add_argument('--response-curves', type=Path, help='分段线性目标响应 CSV')
    parser.add_argument('--binary', type=Path, help='显式指定配套谱库二进制')
    parser.add_argument('--source-bands', type=Path, help='与源波长逐列对应的 FWHM 表（相同 CSV 格式）')
    args = parser.parse_args()
    try:
        result = run(args.header, args.targets, args.binary, args.source_bands, args.response_curves)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, OverflowError, struct.error) as exc:
        parser.exit(2, f'读取或计算失败：{exc}\n')


if __name__ == '__main__':
    main()
