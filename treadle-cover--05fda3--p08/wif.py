"""WIF 1.1 working subset. Warp/pick order is the ascending numeric WIF index."""
import configparser
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Draft:
    shafts: int
    threading: tuple
    picks: tuple


def mask(values):
    return sum(1 << (i - 1) for i in set(values))


def indices(bits):
    return [i + 1 for i in range(bits.bit_length()) if bits & (1 << i)]


def checked_int(value, low, high, field):
    if isinstance(value, bool) or not str(value).isascii() or not str(value).isdecimal():
        raise ValueError(f"{field} requires an integer")
    n = int(value)
    if not low <= n <= high:
        raise ValueError(f"{field} outside {low}..{high}")
    return n


def read_draft(path):
    src = configparser.ConfigParser(interpolation=None, delimiters=('=',), inline_comment_prefixes=(';',))
    # PRIVATE sections belong to the originating program and may contain bare text.
    lines = []
    private = False
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        header = line.split(';', 1)[0].strip()
        if header.startswith('[') and header.endswith(']'):
            private = header[1:-1].upper().startswith('PRIVATE ')
        if not private:
            lines.append(line)
    src.read_string('\n'.join(lines))
    sections = {name.upper(): src[name] for name in src.sections()}
    if len(sections) != len(src.sections()) or src.defaults():
        raise ValueError("ambiguous section names or defaults")
    if sections['WIF']['version'] != '1.1':
        raise ValueError("expected WIF 1.1")
    weave = sections['WEAVING']
    if weave.get('rising shed', '').lower() not in ('true', 'yes', 'on', '1'):
        raise ValueError("an explicitly rising shed is required")
    n = checked_int(weave['shafts'], 1, 8, 'shafts')
    ends = checked_int(sections['WARP']['threads'], 1, 512, 'ends')
    count = checked_int(sections['WEFT']['threads'], 1, 512, 'picks')

    def rows(name, length, maximum):
        data = sections[name]
        if set(data) != {str(i + 1) for i in range(length)}:
            raise ValueError(f"{name} requires exactly rows 1..{length}")
        result = []
        for i in range(1, length + 1):
            raw = data[str(i)].strip()
            values = [] if raw == '0' else [
                checked_int(x.strip(), 1, maximum, f"{name}[{i}]") for x in raw.split(',')]
            if len(values) != len(set(values)):
                raise ValueError(f"{name}[{i}] repeats an index")
            result.append(values)
        return result

    warp = rows('THREADING', ends, n)
    if any(len(line) != 1 for line in warp):
        raise ValueError("each warp end needs one shaft")
    plans = []
    if 'LIFTPLAN' in sections:
        plans.append(tuple(mask(s) for s in rows('LIFTPLAN', count, n)))
    if 'TREADLING' in sections or 'TIEUP' in sections:
        t = checked_int(weave['treadles'], 1, 64, 'source treadles')
        ties = rows('TIEUP', t, n)
        plans.append(tuple(mask(s for pedal in pressed for s in ties[pedal - 1])
                           for pressed in rows('TREADLING', count, t)))
    if not plans or plans[0] != plans[-1]:
        raise ValueError("missing or conflicting lift plan and treadling")
    return Draft(n, tuple(row[0] for row in warp), plans[0])


def encode(items):
    return ','.join(map(str, items)) or '0'


def write_draft(path, draft, board, steps):
    sections = {
        'WIF': ['Version=1.1', 'Date=April 20, 1997', 'Developers=wif@mhsoft.com',
                'Source Program=Treadle Cover', 'Source Version=1'],
        'CONTENTS': [k + '=true' for k in ('WEAVING', 'WARP', 'WEFT', 'THREADING', 'TIEUP', 'TREADLING')],
        'WEAVING': [f'Shafts={draft.shafts}', f'Treadles={len(board)}', 'Rising Shed=true'],
        'WARP': [f'Threads={len(draft.threading)}'],
        'WEFT': [f'Threads={len(steps)}'],
        'THREADING': [f'{i}={s}' for i, s in enumerate(draft.threading, 1)],
        'TIEUP': [f'{i}={encode(indices(s))}' for i, s in enumerate(board, 1)],
        'TREADLING': [f'{i}={encode(step[2])}' for i, step in enumerate(steps, 1)],
    }
    Path(path).write_text('\n'.join(f'[{k}]\n' + '\n'.join(v) + '\n' for k, v in sections.items()), encoding='utf-8')
