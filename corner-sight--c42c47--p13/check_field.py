"""Independently audit an exported field. Uses rational rectangle clipping only."""
import argparse
import json
from pathlib import Path
import sys

from oracle import clip, earliest


def audit(field):
    if not isinstance(field, dict) or field.get('schema') != 'corner-sight/field-1':
        raise ValueError('未知的差异报告格式')
    grid, origin = field['grid'], tuple(field['origin'])
    if not isinstance(grid, list) or not grid or not grid[0] or any(
        not isinstance(row,str) or len(row) != len(grid[0]) or set(row)-set('.#') for row in grid
    ):
        raise ValueError('报告地图无效')
    if (len(origin) != 2 or any(type(v) is not int for v in origin) or
        not 0 <= origin[1] < len(grid) or not 0 <= origin[0] < len(grid[0]) or grid[origin[1]][origin[0]] == '#'):
        raise ValueError('报告观察格无效')
    walls = [(x,y) for y,row in enumerate(grid) for x,c in enumerate(row) if c == '#']
    rows = []
    changes = []
    floors = 0
    for y, row in enumerate(grid):
        values = []
        for x, tile in enumerate(row):
            if tile == '#':
                values.append('#')
                continue
            target = (x,y)
            floors += 1
            xmin, xmax = sorted((x,origin[0]))
            ymin, ymax = sorted((y,origin[1]))
            # Cell centers have half-integer coordinates, so the inclusive cell
            # index box contains every possible edge/vertex contact.
            candidates = [p for p in walls if xmin <= p[0] <= xmax and ymin <= p[1] <= ymax]
            forward = [(p,clip(origin,target,p)) for p in candidates]
            reverse = [(p,clip(target,origin,p)) for p in candidates]
            hits = []
            for policy in ('open','closed'):
                hit = earliest(forward,policy)
                if (hit is None) != (earliest(reverse,policy) is None):
                    raise ValueError(f'{target} 反向可见性不同')
                hits.append(hit)
            op, cl = hits
            if op is not None and cl is None:
                raise ValueError(f'{target} 闭墙不包含开墙遮挡')
            value = '.' if op else '!' if cl else '+'
            values.append(value)
            if value == '!':
                changes.append(dict(target=[x,y], closed_first=dict(t=str(cl[0]),cells=[list(p) for p in cl[1]])))
        rows.append(''.join(values))
    counts = {k:sum(row.count(c) for row in rows)
              for k,c in [('both_visible','+'),('open_only','!'),('both_blocked','.'),('walls','#')]}
    for key, expected in [('rows',rows),('counts',counts),('differences',changes)]:
        if json.dumps(expected,sort_keys=True) != json.dumps(field.get(key),sort_keys=True):
            raise ValueError(f'{key} 与独立有理数裁剪不一致')
    return dict(floor_targets=floors, both_directions_policy_checks=floors*4,
                changed_targets=len(changes), mismatches=0)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report')
    args=parser.parse_args()
    try:
        data=json.loads(Path(args.report).read_text(encoding='utf8'))
        print(json.dumps(audit(data), indent=2))
        return 0
    except (ValueError, KeyError, TypeError, OSError) as e:
        print(f'校验失败：{e}',file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
