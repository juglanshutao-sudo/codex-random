"""Compare a deposited production gvar tuple with a second font engine and all anchor subsets."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import fontTools
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.varLib.iup import iup_contour

from contour import analyze, mask

FONT_SHA256 = '66a80e79d17e4c7cabd162e2916578a4cc08fd19eef6e2a643305eae9c567b2b'
FIXTURE = Path('examples/roboto-mono-h.json')


def extracted(path):
    import freetype
    digest = sha256(path.read_bytes()).hexdigest()
    assert digest == FONT_SHA256, f'Expected pinned font, got {digest}'
    face = freetype.Face(str(path))
    outlines = {}
    for w in (400, 700):
        face.set_var_design_coords([w])
        face.load_char('H', freetype.FT_LOAD_NO_SCALE | freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP)
        outlines[w] = face.glyph.outline.points
    with TTFont(path) as font:
        name = font.getBestCmap()[ord('H')]
        glyf = font['glyf']
        coords, ends, _ = glyf[name].getCoordinates(glyf)
        assert ends == [11] and list(coords) == outlines[400]
        variation = font['gvar'].variations[name][1]
        assert variation.axes == {'wght': (0.0, 1.0, 1.0)}
        assert len(variation.coordinates) == len(coords)+4
        sparse = variation.coordinates[:len(coords)]
        instantiated = instantiateVariableFont(font, {'wght':700}, inplace=False)['glyf']
        assert list(instantiated[name].getCoordinates(instantiated)[0]) == outlines[700]
    target = [[xx-x, yy-y] for (x,y),(xx,yy) in zip(outlines[400],outlines[700])]
    print(f'font sha256 {digest}')
    print('Raw tuple index 1, normalized wght region (0,1,1); four phantom points excluded.')
    print('FreeType', '.'.join(map(str,freetype.version())), 'unscaled unhinted outlines at wght=400 and 700:')
    for w, points in outlines.items():
        print(w, points)
    print('fontTools', fontTools.__version__, 'instantiated peak coordinates agree with FreeType.')
    return dict(title='Roboto Mono · H', tolerance=0, contours=[
        dict(name='H 外缘',coords=[list(p) for p in coords], deltas=[list(d) if d is not None else None for d in sparse], target=target)])


def exhaustive_real(source):
    c = source['contours'][0]
    p = [tuple(a) for a in c['coords']]
    d = [tuple(a) for a in c['target']]
    given = [None if a is None else tuple(a) for a in c['deltas']]
    assert list(iup_contour(given,p)) == d
    opt = analyze(source)['contours'][0]['optimal']
    solutions = []
    tested = 0
    for size in range(len(p)+1):
        for keep in combinations(range(len(p)), size):
            tested += 1
            if list(iup_contour(mask(d, keep), p)) == d:
                solutions.append(keep)
    minimum = len(solutions[0])
    shortest = [list(s) for s in solutions if len(s)==minimum]
    original = [i for i,delta in enumerate(given) if delta is not None]
    assert original in shortest
    assert opt['anchors'] == shortest[0] and opt['solutions'] == len(shortest)
    assert opt['mandatory'] == sorted(set.intersection(*(set(s) for s in shortest)))
    print(f'All {tested} subsets; {len(solutions)} feasible; {len(shortest)} shortest sets of size {minimum}: {shortest}')
    print(f"Original stored set {original}; mandatory {opt['mandatory']}; target deltas {d}")


def deletion_repair():
    source = json.loads(Path('examples/deletion-repair.json').read_text())
    c = source['contours'][0]
    p = [tuple(x) for x in c['coords']]
    d = [tuple(x) for x in c['target']]
    for drops, kept, predicted in [((),[0,1,3],'9/4'),(('0:1',),[0,3],1)]:
        row = analyze(source,drops=drops)['contours'][0]
        ext = iup_contour(mask(d, kept), p)
        max_sq = max((x-u)**2+(y-v)**2 for (x,y),(u,v) in zip(ext,d))
        assert max_sq == (2.25 if not drops else 1)
        assert row['max_error_squared'] == predicted
        assert row['deletion_only']['anchors'] == [0,3]
        print('Retained', kept, 'external deltas', ext, 'exact max error squared', predicted,
              'first failure', row['first_failure'], 'restricted optimum', row['deletion_only']['anchors'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', type=Path, help='核对固定版本字体，另需 freetype-py')
    parser.add_argument('--export', type=Path, help='将核对后的字体数据写为可直接运行的 JSON')
    args = parser.parse_args()
    if args.export and not args.font:
        parser.error('--export 需要 --font')
    if args.font:
        fresh = extracted(args.font)
        if args.export:
            args.export.write_text(json.dumps(fresh,ensure_ascii=False,indent=2)+'\n')
        assert fresh == json.loads(FIXTURE.read_text()), 'Bundled example differs from source font.'
    exhaustive_real(json.loads(FIXTURE.read_text()))
    deletion_repair()
