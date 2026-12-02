"""Auditable post-pitch beer refractometer log. All numbers are exact until export."""
import argparse
import csv
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction as F
from pathlib import Path


@dataclass(frozen=True)
class Band:
    value: F
    low: F
    high: F

    @classmethod
    def reading(cls, value, error):
        return cls(value, value - error, value + error)


def number(token):
    if not re.fullmatch(r'[+-]?(?:[0-9]{1,5}(?:\.[0-9]{0,9})?|\.[0-9]{1,9})', token):
        raise ValueError(f'invalid decimal {token!r} (up to 5 integer and 9 fractional digits)')
    return F(token)


def reading(row, name, error, cap):
    value, half = number(row[name]), number(row[error])
    if half < 0 or value - half < 0 or value + half > cap:
        raise ValueError(f'{name}: reading ± error must lie in [0, {cap}]')
    return Band.reading(value, half)


def inputs(path, names):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        if sorted(reader.fieldnames or []) != sorted(names.split()):
            raise ValueError(f'{path}: expected exactly these columns: {names}')
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f'{path}:{reader.line_num}: incomplete or extra columns')
            yield f'{path}:{reader.line_num}', {k: v.strip() for k, v in row.items()}


def calibrate(path):
    intervals = defaultdict(list)
    for at, row in inputs(path, 'meter sample raw_brix raw_err ref_plato ref_err'):
        try:
            meter, sample = row['meter'], row['sample']
            if not meter or not sample or any(item[0] == sample for item in intervals[meter]):
                raise ValueError('meter and sample required, sample must be unique per meter')
            raw = reading(row, 'raw_brix', 'raw_err', 100)
            reference = reading(row, 'ref_plato', 'ref_err', 100)
            if min(raw.low, reference.low) <= 0:
                raise ValueError('positive lower limits required for calibration')
            intervals[meter].append((sample, raw.low/reference.high, raw.high/reference.low))
        except ValueError as e:
            raise ValueError(f'{at}: {e}') from e
    if not intervals:
        raise ValueError(f'{path}: no calibration samples')
    result = {}
    for meter, samples in intervals.items():
        left = max(samples, key=lambda item: item[1])
        right = min(samples, key=lambda item: item[2])
        if left[1] > right[2]:
            raise ValueError(f'{meter}: incompatible calibration samples {left[0]} and {right[0]}')
        low, high = left[1], right[2]
        result[meter] = Band((low+high)/2, low, high)
    return result


def corrected(original, current, wcf):
    # Both Brix values use one shared positive calibration factor.
    a, b = F(2349, 10**6), F(6276, 10**6)
    low_n = b*current.low - a*original.high
    high_n = b*current.high - a*original.low
    return Band(1 + (b*current.value - a*original.value)/wcf.value,
                1 + min(low_n/wcf.low, low_n/wcf.high),
                1 + max(high_n/wcf.low, high_n/wcf.high))


def utc(token):
    if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)', token):
        raise ValueError('timestamp must include seconds and Z or ±HH:MM')
    return datetime.fromisoformat(token.replace('Z', '+00:00')).astimezone(timezone.utc)


def decimal(value, mode='nearest', digits=6):
    scale = 10**digits
    shifted = value * scale
    if mode == 'low':
        units = shifted.numerator // shifted.denominator
    elif mode == 'high':
        units = -(-shifted.numerator // shifted.denominator)
    else:
        units = round(shifted)
    sign = '-' if units < 0 else ''
    quotient, rest = divmod(abs(units), scale)
    return f'{sign}{quotient}.{rest:0{digits}d}'


def band_fields(band):
    return [decimal(band.value), decimal(band.low, 'low'), decimal(band.high, 'high')]


@dataclass
class Sample:
    time: datetime
    meter: str
    phase: str
    brix: Band
    reference: Band | None


def batches(path):
    grouped = defaultdict(dict)
    for at, row in inputs(path, 'batch timestamp meter phase brix brix_err hydro_sg hydro_err'):
        try:
            name, meter, phase = row['batch'], row['meter'], row['phase']
            if not name or not meter or phase not in ('original', 'fermenting'):
                raise ValueError('batch and meter required; phase must be original or fermenting')
            time = utc(row['timestamp'])
            if time in grouped[name]:
                raise ValueError('duplicate sampling instant in batch')
            brix = reading(row, 'brix', 'brix_err', 100)
            reference = None
            if row['hydro_sg'] or row['hydro_err']:
                if phase == 'original':
                    raise ValueError('hydrometer comparison belongs to a fermenting sample')
                reference = reading(row, 'hydro_sg', 'hydro_err', 2)
                if reference.low <= 0:
                    raise ValueError('hydrometer SG must be positive')
            grouped[name][time] = Sample(time, meter, phase, brix, reference)
        except (ValueError, OverflowError) as e:
            raise ValueError(f'{at}: {e}') from e
    if not grouped:
        raise ValueError(f'{path}: no batch samples')
    return grouped


HEADER = ['batch','timestamp_utc','meter','initial_brix','current_brix','wcf','wcf_low','wcf_high',
          'sg','sg_low','sg_high','hydro_sg','residual','residual_low','residual_high','comparison','hydro_low','hydro_high']


def report(calibration, log):
    rows = []
    for name, keyed in sorted(batches(log).items()):
        series = [keyed[t] for t in sorted(keyed)]
        base = series[0]
        if base.phase != 'original' or len(series) < 2 or any(s.phase != 'fermenting' for s in series[1:]):
            raise ValueError(f'{name}: need one original sample followed by fermenting samples')
        if base.meter not in calibration or any(s.meter != base.meter for s in series):
            raise ValueError(f'{name}: one calibrated meter required throughout batch')
        wcf = calibration[base.meter]
        for sample in series[1:]:
            sg = corrected(base.brix, sample.brix, wcf)
            tail = ['', '', '', '', 'unmeasured', '', '']
            if sample.reference:
                h = sample.reference
                residual = Band(sg.value-h.value, sg.low-h.high, sg.high-h.low)
                status = 'above' if residual.low > 0 else 'below' if residual.high < 0 else 'overlap'
                tail = [decimal(h.value), *band_fields(residual), status, decimal(h.low), decimal(h.high)]
            rows.append([name, sample.time.isoformat().replace('+00:00', 'Z'), base.meter,
                         decimal(base.brix.value), decimal(sample.brix.value), *band_fields(wcf),
                         *band_fields(sg), *tail])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('calibration', type=Path, help='unfermented paired calibration CSV')
    parser.add_argument('book', type=Path, help='per-batch original and fermenting samples CSV')
    args = parser.parse_args()
    try:
        rows = report(calibrate(args.calibration), args.book)
    except (ValueError, OSError, csv.Error) as e:
        parser.exit(2, f'error: {e}\n')
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(HEADER)
    writer.writerows(rows)


if __name__ == '__main__':
    main()
