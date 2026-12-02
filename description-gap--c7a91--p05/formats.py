"""Read local-timeline protected WebVTT cues and an ordered JSON script."""
from dataclasses import dataclass
import json
import re

from scheduler import Line

STAMP = r'(?:(?:[0-9]{2,}):)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}'
TIMING = re.compile(rf'({STAMP})[ \t]+-->[ \t]+({STAMP})(?:[ \t]+.*)?')


@dataclass(frozen=True)
class ProtectedCue:
    track: str
    ordinal: int
    id: str | None
    start: int
    end: int
    text: str


def millis(s):
    parts = [int(n) for n in re.split(r'[:.]', s)]
    if len(parts) == 3:
        parts.insert(0, 0)
    h, m, sec, sub = parts
    return ((h * 60 + m) * 60 + sec) * 1000 + sub


def stamp(ms):
    seconds, frac = divmod(ms, 1000)
    minutes, sec = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f'{h:02d}:{m:02d}:{sec:02d}.{frac:03d}'


def parse_vtt(content, track, duration):
    content = content.removeprefix('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    blocks = re.split(r'\n(?:[ \t]*\n)+', content.strip('\n'))
    header = blocks[0].splitlines()
    if not header or not re.fullmatch(r'WEBVTT(?:[ \t]+.*)?', header[0]) or '-->' in header[0]:
        raise ValueError(f'{track}: 缺少有效 WEBVTT 文件头')
    if any('-->' in row for row in header[1:]):
        raise ValueError(f'{track}: WEBVTT 文件头与首条提示间需要空行')
    if any('X-TIMESTAMP-MAP' in row.upper() for row in header):
        raise ValueError(f'{track}: 请先将分段流转换为影片本地时间轴')
    cues = []
    for block in blocks[1:]:
        rows = block.splitlines()
        if not rows:
            continue
        if re.match(r'^NOTE(?:$|[ \t])', rows[0]) or rows[0] in ('STYLE', 'REGION'):
            if any('-->' in row for row in rows):
                raise ValueError(f'{track}: {rows[0]} 块含意外的时间标记，请检查空行')
            continue
        ordinal = len(cues) + 1
        pos = 0 if '-->' in rows[0] else 1
        match = TIMING.fullmatch(rows[pos]) if len(rows) > pos else None
        if not match:
            raise ValueError(f'{track} 提示 {ordinal}: 无效时间行')
        if any('-->' in row for row in rows[pos + 1:]):
            raise ValueError(f'{track} 提示 {ordinal}: 正文含时间标记，请检查提示间的空行')
        start, end = map(millis, match.groups())
        if not 0 <= start < end <= duration:
            raise ValueError(f'{track} 提示 {ordinal}: 时间超出片长或结束早于开始')
        cues.append(ProtectedCue(track, ordinal, rows[0] if pos else None,
                                 start, end, '\n'.join(rows[pos + 1:])))
    return cues


def integer(obj, key, lower):
    value = obj.get(key)
    if type(value) is not int or value < lower:
        raise ValueError(f'{key} 需要至少为 {lower} 的整数')
    return value


def load_script(content):
    data = json.loads(content)
    if not isinstance(data, dict) or not isinstance(data.get('lines'), list):
        raise ValueError('脚本需要 duration_ms 和 lines 列表')
    duration = integer(data, 'duration_ms', 1)
    lines = []
    ids = set()
    for i, row in enumerate(data['lines'], 1):
        try:
            if not isinstance(row, dict):
                raise ValueError('记录需要是对象')
            ident = row.get('id')
            if not isinstance(ident, str) or not ident.strip() or not ident.isprintable() or ident in ids:
                raise ValueError('id 需要是唯一、可打印的非空字符串')
            text = row.get('text')
            if not isinstance(text, str) or not text.strip():
                raise ValueError('缺少台词')
            text = text.replace('\r\n', '\n').replace('\r', '\n').strip()
            if any(not r.strip() or any(ord(c) < 32 and c != '\t' for c in r)
                   for r in text.split('\n')):
                raise ValueError('台词行含空段或控制字符')
            start = integer(row, 'start_ms', 0)
            end = integer(row, 'end_ms', 1)
            if not start < end <= duration:
                raise ValueError('画面窗口需要在片长内且具有正长度')
            lines.append(Line(ident, text, start, end,
                              integer(row, 'duration_ms', 1), integer(row, 'weight', 0)))
            ids.add(ident)
        except ValueError as err:
            raise ValueError(f'第 {i} 条: {err}') from err
    return duration, lines
