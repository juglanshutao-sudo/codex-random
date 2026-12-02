"""Sprig Grammar | reproducible shape editions. Python 3.10+, standard library."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import tempfile
from collections import Counter
from dataclasses import dataclass
from xml.sax.saxutils import escape

IDENTITY = (1., 0., 0., 1., 0., 0.)


class GrammarError(ValueError):
    """An invalid engraving or an exceeded expansion budget."""


def frame(x, y, angle, sx, sy):
    theta = math.radians(angle)
    u, v = math.cos(theta), math.sin(theta)
    return (u*sx, v*sx, -v*sy, u*sy, x, y)


def compose(parent, local):
    a, b, c, d, e, f = parent
    g, h, i, j, k, l = local
    result = (a*g+c*h, b*g+d*h, a*i+c*j, b*i+d*j, a*k+c*l+e, b*k+d*l+f)
    if any(not math.isfinite(n) or abs(n) > 1e12 for n in result):
        raise GrammarError("world frame exceeds 1e12; reduce scale or depth")
    return result


def choose(rows, ticket):
    for weight, value in rows:
        if ticket < weight:
            return value
        ticket -= weight
    raise GrammarError("weighted ticket outside interval")


def require(condition, message):
    if not condition:
        raise GrammarError(message)


def name(value):
    require(re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]{0,47}', value), f"invalid name {value!r}")
    return value


def color(value):
    require(re.fullmatch(r'#[0-9a-fA-F]{6}', value), f"invalid RGB color {value!r}")
    return value.lower()


def number(value):
    require(re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', value),
            f"expected a finite number, got {value!r}")
    v = float(value)
    require(abs(v) <= 1e6, "numeric magnitude exceeds 1000000")
    return v


def integer(value, lo, hi):
    require(re.fullmatch(r'[0-9]{1,20}', value), f"expected integer {lo}..{hi}")
    v = int(value)
    require(lo <= v <= hi, f"expected integer {lo}..{hi}")
    return v


def path_data(tokens):
    require(tokens and tokens[0] == 'M', 'shape must begin with M')
    i = 0
    pen = False
    while i < len(tokens):
        op = tokens[i]
        require(op in ('M', 'L', 'Q', 'C', 'Z'), f"unknown path command {op}")
        require(op == 'M' or pen, 'start a new contour with M')
        n = {'M':2, 'L':2, 'Q':4, 'C':6, 'Z':0}[op]
        require(i+1+n <= len(tokens), f"short {op} path command")
        for operand in tokens[i+1:i+1+n]:
            number(operand)
        pen = op != 'Z'
        i += n+1
    return ' '.join(tokens)


@dataclass(frozen=True)
class Action:
    op: str
    target: str
    ink: str
    matrix: tuple
    line: int


def parse(text):
    g = {'inks':{}, 'shapes':{}, 'rules':{}, 'limits':{}, 'bounds':{}}
    current = None
    refs = []
    for line, raw in enumerate(text.splitlines(), 1):
        words = raw.partition('//')[0].split()
        if not words:
            continue
        cmd, *args = words
        try:
            if cmd not in ('mark', 'call'):
                current = None
            if cmd == 'title':
                require(args and 'title' not in g, 'expected one title')
                title = ' '.join(args)
                require(len(title) <= 180 and all(c.isprintable() for c in title), 'invalid title')
                g['title'] = title
            elif cmd == 'paper':
                require(len(args) == 3 and cmd not in g, 'expected one paper W H #RRGGBB')
                w, h = (number(v) for v in args[:2])
                require(1 <= w <= 2000 and 1 <= h <= 2000, 'paper size must be 1..2000 mm')
                g[cmd] = (w,h,color(args[2]))
            elif cmd in ('ink', 'shape'):
                table = g[cmd+'s']
                require(len(args) >= 2, f"expected {cmd} NAME VALUE")
                key = name(args[0])
                require(key not in table, f"duplicate {cmd} {key}")
                if cmd == 'ink':
                    require(len(args) == 2, "expected ink NAME #RRGGBB")
                    table[key] = color(args[1])
                else:
                    table[key] = path_data(args[1:])
                    coords = [float(v) for v in args[1:] if v not in ('M','L','Q','C','Z')]
                    xs, ys = coords[::2], coords[1::2]
                    g['bounds'][key] = (min(xs),min(ys),max(xs),max(ys))
            elif cmd == 'start':
                require(len(args) == 1 and cmd not in g, 'expected one start RULE')
                g[cmd] = name(args[0])
                refs.append(('rules', args[0], line))
            elif cmd == 'limit':
                require(len(args) == 2 and args[0] not in g['limits'], 'expected limit RULE COUNT once')
                g['limits'][name(args[0])] = integer(args[1],1,64)
                refs.append(('rules', args[0], line))
            elif cmd == 'rule':
                require(len(args) == 2, 'expected rule NAME INTEGER_WEIGHT')
                current = []
                rows = g['rules'].setdefault(name(args[0]), [])
                rows.append((integer(args[1],1,1000000), current))
            elif cmd in ('mark','call'):
                n = 2 if cmd == 'mark' else 1
                require(current is not None and len(args) in (n,n+5),
                        f"expected {cmd} inside rule, with optional x y angle sx sy")
                matrix = frame(*(number(v) for v in args[n:])) if len(args)>n else IDENTITY
                current.append(Action(cmd,name(args[0]),args[1] if n==2 else '',matrix,line))
                refs.append(('rules' if n==1 else 'shapes', args[0], line))
                if n == 2:
                    refs.append(('inks', args[1], line))
            else:
                raise GrammarError(f"unknown directive {cmd}")
        except GrammarError as error:
            raise GrammarError(f"line {line}: {error}") from None
    for field in ('paper','title','start'):
        require(field in g, f"missing {field}")
    for table, target, line in refs:
        require(target in g[table], f"line {line}: unknown {table[:-1]} {target}")
    return g


def world_bounds(block_bounds, matrix):
    """An affine image of a Bézier control box contains every point of the path."""
    left, top, right, bottom = block_bounds
    a, b, c, d, e, f = matrix
    corners = ((a*x+c*y+e, b*x+d*y+f) for x in (left,right) for y in (top,bottom))
    xs, ys = zip(*corners)
    return (min(xs), min(ys), max(xs), max(ys))


def record_page_fit(report, page, box, action, rule):
    left, top, right, bottom = box
    width, height, _ = page
    if right < 0 or bottom < 0 or left > width or top > height:
        status = 'outside'
    elif left >= 0 and top >= 0 and right <= width and bottom <= height:
        status = 'inside'
    else:
        status = 'possible_bleed'
    report['counts'][status] += 1
    if status != 'inside' and len(report['examples']) < 8:
        report['examples'].append(dict(status=status, rule=rule, line=action.line, shape=action.target,
                                       bounds_mm=[round(v,6) for v in box]))


def expand(g, seed, depth, budget):
    rng = random.Random(seed)
    marks = []
    levels, hits = Counter(), Counter()
    fit = {'counts': dict(inside=0, possible_bleed=0, outside=0), 'examples': []}
    stats = dict(marks=0, expanded=0, pruned=0, actions=0, max_depth=0)

    def spend():
        stats['actions'] += 1
        require(stats['actions'] <= budget, f"seed {seed}: action budget {budget} exceeded; reduce branching")

    def walk(rule, matrix, level):
        spend()
        if level >= depth or levels[rule] >= g['limits'].get(rule, depth):
            stats['pruned'] += 1
            return
        stats['expanded'] += 1
        stats['max_depth'] = max(stats['max_depth'], level+1)
        rows = g['rules'][rule]
        ticket = rng.randrange(sum(w for w, _ in rows)) if len(rows)>1 else 0
        actions = choose(rows,ticket)
        levels[rule] += 1
        hits[rule] += 1
        for action in actions:
            local = compose(matrix, action.matrix)
            if action.op == 'mark':
                spend()
                # Diagnostics and SVG use the same exported coefficients.
                local = tuple(round(v,9) for v in local)
                box = world_bounds(g['bounds'][action.target], local)
                record_page_fit(fit, g['paper'], box, action, rule)
                marks.append((action.target, action.ink, local))
            else:
                walk(action.target, local, level+1)
        levels[rule] -= 1

    walk(g['start'], IDENTITY, 0)
    stats['page_fit'] = fit
    stats['marks'] = len(marks)
    stats['rules'] = dict(sorted(hits.items()))
    return marks, stats


def fmt(x):
    return f'{x:.9f}'.rstrip('0').rstrip('.') if abs(x) >= 0.5e-9 else '0'


def svg(g, seed, marks, ink_plate=None, registered=False):
    width, height, bg = g['paper']
    w, h = fmt(width), fmt(height)
    slug = 5 if registered else 0
    sw, sh = fmt(width+2*slug), fmt(height+2*slug)
    view = f'{-slug} {-slug} {sw} {sh}'
    label = f' · {ink_plate} positive' if ink_plate else ''
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{sw}mm" height="{sh}mm" viewBox="{view}">',
             f'<title>{escape(g["title"])} · seed {seed}{label}</title>', '<defs>']
    for key, d in g['shapes'].items():
        lines.append(f'<path id="block-{key}" fill-rule="evenodd" d="{d}"/>')
    if registered:
        lines.append(f'<clipPath id="trim"><rect width="{w}" height="{h}"/></clipPath>')
    lines.append('</defs>')
    if registered:
        lines.extend([f'<rect x="-5" y="-5" width="{sw}" height="{sh}" fill="#ffffff"/>',
                      '<g clip-path="url(#trim)">'])
    stock = '#ffffff' if ink_plate else bg
    lines.append(f'<rect id="stock" width="{w}" height="{h}" fill="{stock}"/>')
    for shape, ink, matrix in marks:
        t = ' '.join(map(fmt,matrix))
        fill = g['inks'][ink] if ink_plate is None else ('#000000' if ink == ink_plate else '#ffffff')
        lines.append(f'<use xlink:href="#block-{shape}" fill="{fill}" transform="matrix({t})"/>')
    if registered:
        lines.extend(['</g>', '<g id="register" stroke="#000000" stroke-width="0.18" fill="none">'])
        for x in (-2.5,width+2.5):
            for y in (-2.5,height+2.5):
                lines.append(f'<path d="M {fmt(x-1.5)} {fmt(y)} h 3 M {fmt(x)} {fmt(y-1.5)} v 3"/>')
        lines.append('</g>')
    return ('\n'.join(lines+['</svg>', ''])).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def edition(source, output, seeds, depth, budget, separate=False):
    require(not os.path.lexists(output), f"output already exists: {output}")
    with source.open('rb') as f:
        data = f.read(512*1024+1)
    require(len(data) <= 512*1024, 'grammar exceeds 512 KiB')
    g = parse(data.decode('utf-8'))
    book = dict(format='sprig-1', title=g['title'], depth=depth, budget=budget,
                source_sha256=digest(data), plates=[])
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=output.parent,prefix='.sprig-'))
    try:
        (stage/'source.sprig').write_bytes(data)
        remaining_impressions = 500000
        for seed in seeds:
            marks, stats = expand(g, seed, depth, budget)
            image = svg(g, seed, marks)
            filename = f'seed-{seed}.svg'
            (stage/filename).write_bytes(image)
            entry = dict(seed=seed, file=filename, sha256=digest(image), **stats)
            if separate:
                used = {ink for _, ink, _ in marks}
                remaining_impressions -= (len(used)+1)*max(1,len(marks))
                require(remaining_impressions >= 0, 'separation work exceeds 500000 impressions per edition; split seeds or reduce density')
                positives = []
                proof = svg(g, seed, marks, registered=True)
                proof_name = f'seed-{seed}-registered.svg'
                (stage/proof_name).write_bytes(proof)
                entry['registration_proof'] = dict(file=proof_name, sha256=digest(proof), slug_mm=5)
                for ink, rgb in g['inks'].items():
                    if ink not in used:
                        continue
                    positive = svg(g, seed, marks, ink_plate=ink, registered=True)
                    pos_name = f'seed-{seed}-ink-{ink}.svg'
                    (stage/pos_name).write_bytes(positive)
                    positives.append(dict(ink=ink, rgb=rgb, file=pos_name, sha256=digest(positive)))
                entry['separations'] = positives
            book['plates'].append(entry)
        (stage/'edition.json').write_text(json.dumps(book, indent=2, ensure_ascii=False)+'\n', encoding='utf8', newline='\n')
        stage.rename(output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return book


def main():
    p = argparse.ArgumentParser(description="Carve a reproducible edition of physical-size SVG prints.")
    p.add_argument('source', type=Path, help='editable .sprig grammar')
    p.add_argument('output', type=Path, help='new edition directory')
    p.add_argument('--separate', action='store_true', help='also export registered knockout positives for each used ink')
    p.add_argument('--seeds', default='17', help='1–32 distinct unsigned 64-bit integers, separated by commas')
    p.add_argument('--depth', default='32', help='maximum active calls per path, 1..64')
    p.add_argument('--budget', default='30000', help='maximum calls + marks per seed, 1..100000')
    args = p.parse_args()
    try:
        seeds = [integer(x.strip(),0,2**64-1) for x in args.seeds.split(',')]
        require(len(set(seeds)) == len(seeds) <= 32, 'provide 1..32 distinct seeds')
        book = edition(args.source, args.output, seeds, integer(args.depth,1,64), integer(args.budget,1,100000), args.separate)
    except (ValueError, OSError) as error:
        p.exit(2, f'sprig: {error}\n')
    for plate in book['plates']:
        fit = plate["page_fit"]["counts"]
        print(f'{plate["file"]}  {plate["marks"]} marks, {plate["expanded"]} expansions, {plate["pruned"]} pruned; '
              f'{fit["possible_bleed"]} possible bleeds, {fit["outside"]} outside')

if __name__ == '__main__':
    main()
