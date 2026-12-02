"""Physical layout uses millimetres; the tile master has a 100-unit viewBox."""
from html import escape
from math import ceil


def text(x, y, value, size, *, family="sans-serif", color="#173c40",
         anchor="start", weight="normal", extra=""):
    return (f'<text x="{x:g}" y="{y:g}" font-family="{family}" font-size="{size:g}" '
            f'fill="{color}" text-anchor="{anchor}" font-weight="{weight}" {extra}>{escape(str(value))}</text>')


def svg(width, height, contents, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{width:g}mm" height="{height:g}mm" viewBox="0 0 {width:g} {height:g}">'
            f'<title>{escape(title)}</title>\n' + '\n'.join(contents) + '\n</svg>\n')


def tile_defs(data):
    objects = ['<defs>']
    paper = data['paper']
    for i, tile in enumerate(data['tiles']):
        ink, lines = tile['ink'], tile['bands']
        objects += [f'<g id="t{i}"><rect width="100" height="100" fill="{paper}"/>',
                    f'<g transform="rotate({tile["turn"] * 90} 50 50)" fill="none" stroke="{ink}">']
        # Equally spaced tool marks in two quarter-circle channels. All variants
        # meet neighbours at the same edge centres, including on the wrap seam.
        for offset in range(lines):
            radius = 37 + offset * 26 / (lines - 1)
            stroke = 4.5 if offset in (0, lines - 1) else 1.8
            objects.append(f'<path d="M{radius:g} 0 A{radius:g} {radius:g} 0 0 1 0 {radius:g} '
                           f'M{100-radius:g} 100 A{radius:g} {radius:g} 0 0 1 100 {100-radius:g}" '
                           f'stroke-width="{stroke:g}"/>')
        objects.append('</g>')
        objects.append(text(50, 58, tile['glyph'], 24, family="serif", color=ink, anchor="middle", weight="bold",
                            extra=f'paint-order="stroke fill" stroke="{paper}" stroke-width="3"'))
        objects.append('</g>')
    return '\n'.join(objects + ['</defs>'])


def stamp(x, y, size, tile):
    return f'<use xlink:href="#t{tile}" transform="translate({x:.6f} {y:.6f}) scale({size / 100:.9f})"/>'


def repeat(data, rows):
    n = len(data['tiles'])
    tile_size = 12
    objects = [tile_defs(data)]
    for row in rows:
        for x, tile in enumerate(row.before):
            objects.append(stamp(x * tile_size, row.i * tile_size, tile_size, tile))
    return svg(n * tile_size, len(rows) * tile_size, objects, data['title'] + ' — repeat unit')


def rule(y, x1=15, x2=195):
    return f'<path d="M{x1:g} {y:g}H{x2:g}" fill="none" stroke="#5a6a65" stroke-width=".22"/>'


def proof(data, rows, period, digest):
    n, total = len(data['tiles']), len(rows)
    # Never enlarge six glyphs into a few oversized posters for a short score.
    size = min(165 / n, 30)
    per_page = int(173 / size)
    pages = ceil(total / per_page)
    for page in range(pages):
        subset = rows[page * per_page:(page + 1) * per_page]
        title = data['title']
        objects = [tile_defs(data), f'<rect width="210" height="297" fill="{data["paper"]}"/>',
                   rule(11), text(15, 17, 'PERMUTATION PRESS', 3.4, weight='bold'),
                   text(195, 17, f'IMPRESSION   {page+1:02} / {pages:02}', 3.1, family='monospace', anchor='end'),
                   text(14.5, 38, title, min(19, 137 / max(1, len(title)) * 1.55), family='serif'),
                   text(15, 47, data['edition'], 4.2), rule(51),
                   text(15, 57, 'ROW', 2.7, family='monospace'),
                   text(30, 57, 'POSITION', 2.7, family='monospace'),
                   text(195, 57, f'{n} TILES   /   {period} PASSES   /   {total} ROWS', 2.7,
                        family='monospace', anchor='end')]
        left, top = 30, 68
        for x in range(n):
            objects.append(text(left + (x + 0.5) * size, 64.5, f'{x+1:02}', 2.6, anchor='middle', family='monospace'))
        for y, row in enumerate(subset):
            cy = top + (y + .5) * size
            objects += [text(15, cy, f'{row.i:03}', 3.9, family='monospace'),
                        text(15, cy + 4.2, data['score'][row.stage]['mark'], 2.6, family='monospace')]
            for x, tile in enumerate(row.before):
                objects.append(stamp(left + x * size, top + y * size, size, tile))
        objects += [f'<rect x="{left:g}" y="{top:g}" width="{n*size:g}" height="{len(subset)*size:g}" '
                    'fill="none" stroke="#173c40" stroke-width=".2"/>', rule(246),
                    text(15, 254, 'READING THE IMPRESSION', 3, weight='bold'),
                    text(15, 263, 'Read across the sheet to set the blocks.', 4.4, family='serif'),
                    text(15, 269, 'The mark beside each row names the move to the next.', 3.6),
                    text(15, 275, 'Read the inverse ledger upwards to dismantle the repeat.', 3.6),
                    rule(282), text(15, 288, f'SCORE  {digest[:12].upper()}', 2.9, family='monospace'),
                    text(195, 288, f'ROWS  {subset[0].i:03}–{subset[-1].i:03}', 2.9, family='monospace', anchor='end')]
        yield svg(210, 297, objects, title + f' — proof {page + 1}')


def legend(data, moves, digest):
    """A single physical key for 2–12 blocks and up to 16 named moves."""
    from score import notation, power

    objects = [tile_defs(data), f'<rect width="210" height="297" fill="{data["paper"]}"/>', rule(11),
               text(15, 17, 'PERMUTATION PRESS', 3.4, weight='bold'),
               text(195, 17, 'WORKSHOP KEY', 3.1, family='monospace', anchor='end'),
               text(14.5, 37, 'Inverse ledger', 15, family='serif'),
               text(15, 47, data['title'] + '  /  ' + data['edition'], 3.6), rule(51),
               text(15, 60, 'BLOCK INVENTORY', 3.1, weight='bold')]
    for i, tile in enumerate(data['tiles']):
        x = 15 + 15 * i
        objects += [stamp(x, 65, 13, i), text(x + 6.5, 84, f'{i+1:02}', 3,
                                               family='monospace', anchor='middle')]
    objects += [rule(90), text(15, 98, 'MARK', 3, weight='bold'),
                text(38, 98, 'REVERSE MOVE  /  SOURCE TO DESTINATION', 3, weight='bold')]
    for i, (stage, move) in enumerate(zip(data['score'], moves)):
        y = 108 + i * 8.4
        objects += [text(15, y, stage['mark'], 3.6, family='monospace', weight='bold'),
                    text(38, y, notation(power(move, -1)), 3.2, family='monospace')]
    objects += [rule(246), text(15, 255, 'UNDO ONE ROW', 3, weight='bold'),
                text(15, 264, 'Start at the later row. Look up the earlier row’s mark.', 3.8),
                text(15, 271, 'Within each cycle move each block to the next listed position.', 3.8),
                text(15, 278, 'The final block wraps to the first position. Empty () holds the row.', 3.5),
                rule(282), text(15, 288, f'SCORE  {digest[:12].upper()}', 2.9, family='monospace')]
    return svg(210, 297, objects, data['title'] + ' — inverse ledger key')
