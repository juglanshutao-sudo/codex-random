"""Audit ordered OpenType fallback on extended grapheme boundaries."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import NamedTemporaryFile
import unicodedata

from report_checks import check_report
from fontTools import __version__ as fonttools_version
from fontTools.ttLib import TTFont, TTLibError

ROOT = Path(__file__).resolve().parent
SCHEMA = 'glyph-relay/1'

def digest(data):
    return sha256(data).hexdigest()

def cp(value):
    return f'U+{value:04X}'

def selector(value):
    return 0xFE00 <= value <= 0xFE0F or 0xE0100 <= value <= 0xE01EF

def invisible(value):
    # Explicit non-printing layout inputs. Mongolian FVS uses contextual shaping.
    return (value in {0x00AD, 0x034F, 0x061C, 0x180B, 0x180C, 0x180D, 0x180E, 0x180F, 0xFEFF}
            or 0x200B <= value <= 0x200F or 0x202A <= value <= 0x202E
            or 0x2060 <= value <= 0x2064 or 0x2066 <= value <= 0x206F
            or 0xE0020 <= value <= 0xE007F
            or unicodedata.category(chr(value)) in {'Cc','Zl','Zp'})

def segment(text):
    run = subprocess.run(['node', str(ROOT / 'segment.cjs')], input=text.encode(), capture_output=True)
    if run.returncode:
        raise ValueError('Intl.Segmenter failed: ' + run.stderr.decode(errors='replace')[:300])
    engine = json.loads(run.stdout)
    lengths = engine.pop('lengths')
    return engine, lengths

class Face:
    def __init__(self, index, path):
        data = path.read_bytes()
        if data[:4] not in (b'\x00\x01\x00\x00', b'OTTO', b'true'):
            raise ValueError(f'{path}: expected a standalone TTF or OTF font')
        try:
            with TTFont(BytesIO(data)) as font:
                tables = font['cmap'].tables
                best = font.getBestCmap()
                if best is None:
                    raise ValueError('font has no Unicode base cmap')
                chosen = next(table for table in tables if table.cmap is best)
                glyphs = font.getReverseGlyphMap()
                self.nominal = {key: glyphs.get(name, 0) for key, name in best.items()}
                self.variants = {}
                for table in tables:
                    if table.format == 14 and (table.platformID, table.platEncID) == (0,5):
                        for vs, pairs in table.uvsDict.items():
                            for base, name in pairs:
                                gid = self.nominal.get(base, 0) if name is None else glyphs.get(name, 0)
                                self.variants[(base, vs)] = (gid, 'default' if name is None else 'nondefault')
                self.id = f'F{index}'
                self.meta = dict(id=self.id, file=path.name, sha256=digest(data),
                                 family=font['name'].getBestFamilyName() if 'name' in font else None,
                                 base_cmap=[chosen.platformID, chosen.platEncID, chosen.format],
                                 variation_pairs=len(self.variants))
        except (TTLibError, KeyError, IndexError, ValueError, struct.error, AssertionError) as error:
            raise ValueError(f'{path}: invalid OpenType data ({error})') from error

    def check(self, values):
        covered, gaps = [], []
        i = 0
        while i < len(values):
            value = values[i]
            if selector(value):
                gaps.append(dict(code=cp(value), reason='unpaired-selector'))
            elif i + 1 < len(values) and selector(values[i+1]) and not invisible(value):
                vs = values[i+1]
                gid, kind = self.variants.get((value, vs), (0, None))
                pair = f'{cp(value)} {cp(vs)}'
                if gid:
                    covered.append(dict(code=pair, gid=gid, via='cmap14-' + kind))
                else:
                    gaps.append(dict(code=pair, reason='variation-unmapped'))
                i += 1
            elif invisible(value):
                pass
            else:
                gid = self.nominal.get(value, 0)
                if gid:
                    covered.append(dict(code=cp(value), gid=gid, via='base-cmap'))
                else:
                    gaps.append(dict(code=cp(value), reason='no-glyph'))
            i += 1
        return dict(font=self.id, covered=covered, gaps=gaps)

def analyze(textpath, paths):
    raw = textpath.read_bytes()
    text = raw.decode('utf8')
    faces = [Face(i+1, p) for i, p in enumerate(paths)]
    engine, lengths = segment(text)
    rows, runs = [], []
    scalar = byte = 0
    for index, size in enumerate(lengths):
        piece = text[scalar:scalar+size]
        values = list(map(ord, piece))
        sf, bf = scalar + size, byte + len(piece.encode())
        controls = [cp(v) for v in values if invisible(v)]
        row = dict(index=index, text=piece, scalars=[scalar,sf], utf8=[byte,bf],
                   codes=[cp(v) for v in values], layout_inputs=controls, candidates=[])
        font_id = None
        if len(controls) == len(values):
            status = 'layout'
        else:
            status = 'missing'
            for face in faces:
                trace = face.check(values)
                row['candidates'].append(trace)
                if not trace['gaps']:
                    status, font_id = 'cmap-candidate', face.id
                    break
        row.update(status=status, font=font_id)
        rows.append(row)
        if runs and (runs[-1]['font'], runs[-1]['status']) == (font_id,status):
            runs[-1]['clusters'][1] = index+1
            runs[-1]['scalars'][1] = sf
            runs[-1]['utf8'][1] = bf
        else:
            runs.append(dict(clusters=[index,index+1], scalars=[scalar,sf], utf8=[byte,bf],
                             font=font_id, status=status))
        scalar, byte = sf, bf
    core = digest((ROOT/'glyph_relay.py').read_bytes() + (ROOT/'segment.cjs').read_bytes())
    counts = Counter(row['status'] for row in rows)
    return dict(schema=SCHEMA, engine=dict(**engine,fonttools=fonttools_version,
                python_unicode=unicodedata.unidata_version, core_sha256=core),
                text_sha256=digest(raw), fonts=[face.meta for face in faces],
                policy='ordered-full-cluster-cmap/strict-uvs/no-shaping',
                summary=dict(clusters=len(rows), runs=len(runs), candidate=counts['cmap-candidate'],
                             missing=counts['missing'], layout=counts['layout']),
                runs=runs, clusters=rows)

def quote(value):
    # Protect the terminal against bidi controls, line breaks and ESC in names/text.
    encoded = json.dumps(value, ensure_ascii=False)
    return ''.join(c if c.isprintable() or c in {'\u200c','\u200d'} else ascii(c)[1:-1]
                   for c in encoded)

def display(report, detail=None):
    if detail is not None and not 0 <= detail < len(report['clusters']):
        raise ValueError('cluster index outside report')
    counts = report['summary']
    print(f"{counts['clusters']} clusters / {counts['runs']} runs / {counts['missing']} missing")
    for face in report['fonts']:
        print(f"  {face['id']}  {quote(face['file'])}  {face['sha256'][:12]}")
    for ordinal, run in enumerate(report['runs']):
        first, last = run['clusters']
        text = ''.join(r['text'] for r in report['clusters'][first:last])
        print(f"run {ordinal:>2}  {first:4}..{last:<4} {run['font'] or '-':<3} {run['status']:<14} {quote(text)}")
    if detail is not None:
        print(json.dumps(report['clusters'][detail], indent=2, ensure_ascii=True))

def save_json(path, report):
    temp = None
    try:
        with NamedTemporaryFile('w', encoding='utf8', dir=path.parent, delete=False) as stream:
            temp = Path(stream.name)
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        os.replace(temp, path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)

def read_report(path):
    report = json.loads(path.read_text(encoding='utf8'))
    if not isinstance(report, dict) or report.get('schema') != SCHEMA:
        raise ValueError('unrecognized report schema')
    check_report(report)
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='action', required=True)
    audit = subs.add_parser('audit', help='assign clusters and save a JSON report')
    audit.add_argument('--out', required=True, type=Path)
    audit.add_argument('--fail-on-missing', action='store_true')
    inspect = subs.add_parser('inspect', help='reopen a report and show runs or one cluster')
    inspect.add_argument('--cluster', type=int)
    replay = subs.add_parser('replay', help='repeat the audit and check the saved report against its inputs')
    for cmd in [inspect,replay]:
        cmd.add_argument('report', type=Path)
    for cmd in [audit,replay]:
        cmd.add_argument('--text', required=True, type=Path)
        cmd.add_argument('--font', required=True, action='append', type=Path, help='repeat in fallback order')
    args = parser.parse_args()
    try:
        if args.action == 'inspect':
            display(read_report(args.report), args.cluster)
        elif args.action == 'audit':
            if args.out.resolve() in {p.resolve() for p in [args.text, *args.font]}:
                raise ValueError('report path overlaps an input')
            report = analyze(args.text, args.font)
            save_json(args.out, report)
            display(report)
            if args.fail_on_missing and report['summary']['missing']:
                return 3
        else:
            expected = read_report(args.report)
            current = analyze(args.text, args.font)
            if current != expected:
                keys = sorted(k for k in current.keys() | expected.keys() if current.get(k) != expected.get(k))
                raise ValueError('replay differs in: ' + ', '.join(keys))
            print(f"Replay matches all {len(current['clusters'])} clusters and {len(current['runs'])} runs.")
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        print('glyph-relay:', error, file=sys.stderr)
        return 2
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
