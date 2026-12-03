"""Read sequential Artisan exports or explicitly mapped delimited files."""
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

EVENTS = ('CHARGE', 'DRYe', 'FCs', 'DROP')
PHASES = ('干燥', '褐变', '发展')
ALIASES = {'charge':'CHARGE','drye':'DRYe','dryend':'DRYe','fcs':'FCs','fcstart':'FCs',
           'drop':'DROP','投豆':'CHARGE','转黄':'DRYe','一爆':'FCs','出豆':'DROP','下豆':'DROP'}

@dataclass
class Profile:
    name: str
    clock: list
    temp: list
    anchors: list
    source: dict

def clock(value):
    s = str(value).strip()
    if re.fullmatch(r'-?\d+(\.\d+)?', s):
        v = float(s)
    elif re.fullmatch(r'-?\d+:[0-5]\d(\.\d+)?', s) or re.fullmatch(r'-?\d+:[0-5]\d:[0-5]\d(\.\d+)?', s):
        v = 0
        for part in s.lstrip('-').split(':'):
            v = 60 * v + float(part)
        if s.startswith('-'):
            v = -v
    else:
        raise ValueError(f'无法解析时刻 {s!r}，请用经过秒数、mm:ss 或 hh:mm:ss')
    if not math.isfinite(v):
        raise ValueError(f'时刻溢出 {s!r}')
    return v

def event_name(s):
    return ALIASES.get(re.sub(r'[\s_-]', '', s.lower()))

def read_rows(path, delim=None):
    with open(path, encoding='utf-8-sig', newline='') as f:
        probe = f.read(8192)
        if not probe.strip():
            raise ValueError(f'{path} 为空')
        first = next(line for line in probe.splitlines() if line.strip())
        d = delim or max(('\t', ';', ','), key=first.count)
        if d not in ('\t',';',','):
            raise ValueError('delimiter 只接受制表符、逗号或分号')
        f.seek(0)
        reader = csv.reader(f, delimiter=d)
        rows = []
        start = 1
        for cells in reader:
            if any(cell.strip() for cell in cells):
                rows.append((start, [cell.strip() for cell in cells]))
            start = reader.line_num + 1
        if not rows:
            raise ValueError(f'{path} 没有有效记录')
        return rows

def read_profile(path, cfg, config_dir):
    valid = {'name','time','temperature','unit','event','event_labels','events_file','event_time','event_name','delimiter','missing'}
    if not isinstance(cfg, dict) or set(cfg) - valid:
        raise ValueError(f'{path} 的映射含未知字段或格式错误')
    rows = read_rows(path, cfg.get('delimiter'))
    native = any(v.lower().startswith('unit:') for v in rows[0][1]) and len(rows) >= 2 and 'Time1' in rows[1][1]
    meta = dict(cell.split(':',1) for cell in rows.pop(0)[1] if ':' in cell) if native else {}
    _, head = rows.pop(0)
    def column(key, default, optional=False):
        wanted = cfg.get(key, default)
        if wanted not in head:
            if optional and key not in cfg:
                return None
            raise ValueError(f'{path} 缺列 {wanted!r}；现有列 {head}')
        return head.index(wanted)
    ti = column('time','Time1')
    vi = column('temperature','BT')
    ei = column('event','Event',True)
    if native and head[ti] != 'Time1':
        raise ValueError('Artisan 元数据锚点采用 Time1；请将时间列设为 Time1')
    u = str(cfg.get('unit', meta.get('Unit',''))).upper().replace('°','').strip()
    if u not in ('C','F'):
        raise ValueError(f'{path} 温度单位须在映射 unit 或导出 Unit 中注明 C 或 F')
    if 'unit' in cfg and native and u != meta.get('Unit','').upper():
        raise ValueError(f'{path} 映射单位与导出 Unit 冲突')
    src, times, temps, rollover = {}, [], [], []
    def source_clock(raw, origin):
        if native and re.fullmatch(r'\d+:60', raw):
            rollover.append({'source':origin, 'literal':raw})
            return (int(raw.split(':')[0])+1)*60.0
        try:
            return clock(raw)
        except ValueError as exc:
            raise ValueError(f'{path} {origin}：{exc}') from exc
    labels = cfg.get('event_labels',{})
    if not isinstance(labels,dict) or any(v not in EVENTS for v in labels.values()):
        raise ValueError('event_labels 必须从原标记映射至 CHARGE、DRYe、FCs、DROP')
    def register(name, time, origin):
        if name in src and abs(src[name]['seconds'] - time) > 1e-7:
            raise ValueError(f'{path} 事件 {name} 的时刻冲突：{src[name]} 与 {origin}={time:g}s')
        if name not in src:
            src[name] = {'seconds':time,'sources':[]}
        src[name]['sources'].append(origin)
    for ev in EVENTS:
        if meta.get(ev):
            register(ev, source_clock(meta[ev], ev), '元数据 '+ev)
    missing = cfg.get('missing', [])
    if not isinstance(missing, list):
        raise ValueError('missing 必须是缺测值列表')
    tokens = {'', 'na', 'nan', 'n/a', 'null', *(str(v).lower() for v in missing)}
    for n, row in rows:
        if ti >= len(row):
            raise ValueError(f'{path} 第 {n} 行缺少时刻')
        t = source_clock(row[ti], f'{head[ti]} 行 {n}')
        if times and t <= times[-1]:
            raise ValueError(f'{path} 第 {n} 行时刻须严格递增，实为 {row[ti]}')
        cell = row[vi] if vi < len(row) else ''
        temp = None
        if cell.lower() not in tokens:
            try:
                v = float(cell.replace(',','.'))
            except ValueError:
                raise ValueError(f'{path} 第 {n} 行温度无法解析 {cell!r}') from None
            if not math.isfinite(v):
                raise ValueError(f'{path} 第 {n} 行温度无穷')
            if not (native and v == -1):
                temp = (v-32)*5/9 if u == 'F' else v
        times.append(t)
        temps.append(temp)
        if ei is not None and ei < len(row):
            for label in re.split(r'[;,\|]',row[ei]):
                ev = labels.get(label.strip()) or event_name(label)
                if ev:
                    register(ev, t, f'{head[ei]} 行 {n}')
    if 'events_file' in cfg:
        ep = config_dir / cfg['events_file']
        er = read_rows(ep)
        _, eh = er.pop(0)
        try:
            name_i = eh.index(cfg.get('event_name','event'))
            time_i = eh.index(cfg.get('event_time','time'))
        except ValueError:
            raise ValueError(f'{ep} 需要事件名和原时刻两列，现有 {eh}') from None
        for i, row in er:
            if max(name_i,time_i) >= len(row):
                raise ValueError(f'{ep} 第 {i} 行缺列')
            ev = labels.get(row[name_i]) or event_name(row[name_i])
            if ev:
                try:
                    stamp = clock(row[time_i])
                except ValueError as exc:
                    raise ValueError(f'{ep} 第 {i} 行：{exc}') from exc
                register(ev, stamp, f'{ep.name} 行 {i}')
    missing_ev = [ev for ev in EVENTS if ev not in src]
    if missing_ev:
        raise ValueError(f'{path} 缺少事件 {", ".join(missing_ev)}；可在 events_file 补录原时刻')
    anchors = [src[ev]['seconds'] for ev in EVENTS]
    if any(a>=b for a,b in zip(anchors,anchors[1:])):
        raise ValueError(f'{path} 事件须按 CHARGE < DRYe < FCs < DROP 排列')
    if len(times) < 2:
        raise ValueError(f'{path} 至少需要两个采样时刻')
    return Profile(str(cfg.get('name',Path(path).stem)),times,temps,anchors,
                   {'file':Path(path).name,'time_column':head[ti],'temperature_column':head[vi],
                    'unit':u,'clock_carries':rollover,'events':src,'samples':len(times),'missing_samples':temps.count(None)})
