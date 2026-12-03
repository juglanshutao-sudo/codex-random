"""Read the ASCII ADI interchange form without interpreting unused field values."""
import re

TAG = re.compile(rb'<([a-z0-9_]+)(?::([0-9]+)(?::([a-z]))?)?>', re.I)
LOC = re.compile(r'[A-R]{2}[0-9]{2}(?:[A-X]{2}(?:[0-9]{2})?)?', re.I | re.ASCII)


def parse(raw):
    header, rows, fields = {}, [], {}
    pos = 0
    header_seen = False
    while (start := raw.find(b'<', pos)) != -1:
        match = TAG.match(raw, start)
        if match is None:
            raise ValueError(f'字节 {start} 的字段标签损坏')
        name = match[1].decode().upper()
        pos = match.end()
        if name in ('EOH', 'EOR'):
            if match[2] is not None:
                raise ValueError(f'字节 {start} 的 {name} 不应有长度')
            if name == 'EOH':
                if rows or header_seen:
                    raise ValueError(f'字节 {start} 出现重复或错位 EOH')
                header_seen, header = True, fields
            else:
                rows.append(fields)
            fields = {}
            continue
        if name == 'APP_LOTW_EOF' and match[2] is None and not fields and not raw[pos:].strip():
            break
        if match[2] is None:
            raise ValueError(f'字节 {start} 缺少 {name} 长度')
        end = pos + int(match[2])
        if end > len(raw):
            raise ValueError(f'字节 {start} 的 {name} 超出文件')
        if name in fields:
            raise ValueError(f'原始记录 {len(rows)+1} 重复字段 {name}')
        fields[name] = raw[pos:end].decode('ascii')
        pos = end
    if fields and set(fields) != {'APP_LOTW_EOF'}:
        raise ValueError(f'原始记录 {len(rows)+1} 缺少 EOR')
    if not header_seen and not rows:
        raise ValueError('找不到 ADI 记录或文件头')
    if header.get('PROGRAMID','').strip().upper() == 'LOTW' and 'APP_LOTW_NUMREC' in header:
        count = header['APP_LOTW_NUMREC'].strip()
        if not count.isdigit() or int(count) != len(rows):
            raise ValueError('LoTW 声明的记录数与实际记录数不符')
    return header, rows


def locator(value):
    value = value.strip().upper()
    if not LOC.fullmatch(value):
        raise ValueError('需要完整的 4、6 或 8 位定位符')
    return value


def coordinates(grid):
    return ((ord(grid[0])-65)*10 + int(grid[2]), (ord(grid[1])-65)*10 + int(grid[3]))


def grid_list(value):
    grids = sorted(locator(word) for word in value.split(','))
    if len(grids) not in (2, 4) or any(len(g) != 4 for g in grids) or len(set(grids)) != len(grids):
        raise ValueError('边界须列 2 或 4 个互异四位格')
    coords = set(map(coordinates, grids))
    xs = sorted({x for x, y in coords})
    ys = sorted({y for x, y in coords})
    x_adjacent = len(xs) == 1 or (len(xs) == 2 and xs[1]-xs[0] in (1, 179))
    y_adjacent = len(ys) == 1 or (len(ys) == 2 and ys[1]-ys[0] == 1)
    if not (x_adjacent and y_adjacent and len(xs)*len(ys) == len(grids)):
        raise ValueError('所列方格未共享同一条边或四格交点')
    return grids


def location(fields, prefix=''):
    single = fields.get(prefix+'GRIDSQUARE', '').strip()
    multi = fields.get(prefix+'VUCC_GRIDS', '').strip()
    if multi:
        grids = grid_list(multi)
        if single and locator(single)[:4] not in grids:
            raise ValueError('单格与边界方格不一致')
        return grids
    return [locator(single)]
