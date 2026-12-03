"""Independent WIF drawdown reader. First warp end and first pick are index 1."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


def unpack(path):
    sections = {}
    curr = None
    private = False
    for raw in Path(path).read_text(encoding='utf-8-sig').splitlines():
        line = raw.split(';', 1)[0].strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('[') and line.endswith(']'):
            name = line[1:-1].upper()
            private = name.startswith('PRIVATE ')
            if private:
                continue
            if name in sections:
                raise ValueError(f'duplicate section {name}')
            curr = sections[name] = {}
        elif not private:
            key, value = line.split('=', 1)
            key = key.strip().upper()
            if curr is None or key in curr:
                raise ValueError('misplaced or repeated WIF field')
            curr[key] = value.strip()
    if sections['WIF']['VERSION'] != '1.1' or sections['WEAVING']['RISING SHED'].lower() not in ('yes','true','on','1'):
        raise ValueError('requires rising WIF 1.1')
    shafts = int(sections['WEAVING']['SHAFTS'])
    ends = int(sections['WARP']['THREADS'])
    count = int(sections['WEFT']['THREADS'])
    if not (1 <= shafts <= 8 and 1 <= ends <= 512 and 1 <= count <= 512):
        raise ValueError('unsupported dimensions')
    def table(name, n, top):
        rows = sections[name]
        if set(rows) != {str(i) for i in range(1, n+1)}:
            raise ValueError(f'incomplete {name}')
        result=[]
        for i in range(1, n+1):
            raw = rows[str(i)]
            line = () if raw == '0' else tuple(int(v) for v in raw.split(','))
            if len(set(line)) != len(line) or any(not 1 <= v <= top for v in line):
                raise ValueError(f'invalid {name} row {i}')
            result.append(frozenset(line))
        return result
    warp = table('THREADING', ends, shafts)
    if any(len(row)!=1 for row in warp):
        raise ValueError('requires one shaft per warp end')
    warp = [next(iter(row)) for row in warp]
    lifts = table('LIFTPLAN', count, shafts) if 'LIFTPLAN' in sections else None
    if 'TIEUP' in sections or 'TREADLING' in sections:
        pedals = int(sections['WEAVING']['TREADLES'])
        if not 1 <= pedals <= 64:
            raise ValueError('unsupported source pedal count')
        board = table('TIEUP', pedals, shafts)
        foot = table('TREADLING', count, pedals)
        replay = [frozenset().union(*(board[j-1] for j in row)) for row in foot]
        if lifts is not None and lifts != replay:
            raise ValueError('inconsistent WIF encodings')
        lifts = replay
    if lifts is None:
        raise ValueError('missing sheds')
    return shafts, warp, lifts


def compare(source, output):
    ns, warp, before = unpack(source)
    ms, ends, after = unpack(output)
    if (ns, warp, len(before)) != (ms, ends, len(after)):
        raise ValueError('shaft count, threading or pick count changed')
    digest = sha256()
    for p, (a,b) in enumerate(zip(before,after), 1):
        for w, (s,t) in enumerate(zip(warp,ends),1):
            if (s in a) != (t in b):
                raise ValueError(f'pick {p} warp end {w} changed')
            digest.update(bytes([int(t in b)]))
        if a != b:
            raise ValueError(f'pick {p} lifted shaft mismatch')
    return dict(equal=True,picks=len(before),warp_ends=len(warp),cells=len(before)*len(warp),
                drawdown_sha256=digest.hexdigest())


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description='Independently replay two rising WIF drafts')
    parser.add_argument('source')
    parser.add_argument('output')
    args=parser.parse_args()
    try:
        print(json.dumps(compare(args.source,args.output), indent=2))
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(2, f'verification failed: {exc}\n')
