"""Streaming, fixed-width IGRA v2 station sounding reader."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import date
from io import TextIOWrapper
from pathlib import Path
import zipfile


@dataclass(frozen=True)
class Level:
    line: int
    kind: int
    subtype: int
    pressure_pa: int | None
    height_m: int | None
    temp_c: float | None
    pflag: str
    zflag: str
    tflag: str
    raw: str

    def record(self):
        return asdict(self)


@contextmanager
def open_station(path):
    if path.suffix.lower() == '.zip' or zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            entries = [x for x in archive.infolist()
                       if not x.is_dir() and Path(x.filename).suffix.lower() == '.txt']
            if len(entries) != 1:
                raise ValueError('ZIP must contain exactly one station .txt member')
            with archive.open(entries[0]) as data, TextIOWrapper(data, encoding='ascii') as text:
                yield text
    else:
        with path.open(encoding='ascii') as text:
            yield text


def read_level(raw, line):
    if len(raw) < 51 or raw[0] not in '123' or raw[1] not in '012':
        raise ValueError(f'line {line}: invalid IGRA level record')
    try:
        pressure, height, temperature = (int(raw[a:b]) for a,b in ((9,15),(16,21),(22,27)))
    except ValueError as exc:
        raise ValueError(f'line {line}: invalid PRESS, GPH or TEMP integer') from exc
    for col in (15,21,27):
        if raw[col] not in ' AB':
            raise ValueError(f'line {line}: unknown processing flag {raw[col]!r}')
    return Level(line, int(raw[0]), int(raw[1]), None if pressure == -9999 else pressure,
                 None if height in (-8888,-9999) else height,
                 None if temperature in (-8888,-9999) else temperature/10,
                 raw[15].strip(),raw[21].strip(),raw[27].strip(),raw)


def soundings(text):
    lines = enumerate(text,1)
    seen = False
    station = None
    for line, header in lines:
        raw = header.rstrip('\r\n')
        if len(raw) < 71 or not raw.startswith('#'):
            raise ValueError(f'line {line}: expected IGRA header after declared NUMLEV records')
        try:
            day = date(int(raw[13:17]),int(raw[18:20]),int(raw[21:23]))
            hour = int(raw[24:26])
            count = int(raw[32:36])
            if count < 0 or (hour != 99 and not 0 <= hour <= 23):
                raise ValueError
        except ValueError as exc:
            raise ValueError(f'line {line}: invalid date, hour or NUMLEV') from exc
        if station and station != raw[1:12]:
            raise ValueError(f'line {line}: station changed in single-station file')
        station = raw[1:12]
        rows = []
        for _ in range(count):
            item = next(lines,None)
            if item is None or item[1].startswith('#'):
                raise ValueError(f'line {line}: NUMLEV declares {count}, obtained {len(rows)}')
            row_line, body = item
            rows.append(read_level(body.rstrip('\r\n'),row_line))
        seen = True
        yield {'station':station, 'date_utc':day.isoformat(), 'nominal_hour_utc':None if hour==99 else hour,
               'release_hhmm_raw':raw[27:31], 'numlev':count, 'header_line':line,
               'pressure_source':raw[37:45].strip(), 'nonpressure_source':raw[46:54].strip(),
               'header_raw':raw}, rows
    if not seen:
        raise ValueError('empty station input')
