"""Compare HarfBuzz runs with exact em-normalized positions and outline geometry."""
import argparse
import csv
import hashlib
import io
import json
import os
from fractions import Fraction
from pathlib import Path
import re
import struct
import sys
from tempfile import TemporaryDirectory
from contextlib import ExitStack

from fontTools import version as ft_version
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont, TTLibError

from shape import Shaper


def canonical_cycle(items):
    """Lexicographically minimal cyclic rotation in linear time."""
    n = len(items)
    if n < 2:
        return tuple(items)
    doubled = items * 2
    i,j,k = 0,1,0
    while i < n and j < n and k < n:
        a,b = doubled[i+k], doubled[j+k]
        if a == b:
            k += 1
        else:
            if a > b:
                i = max(j + 1, i + k + 1)
            else:
                j = max(i + 1, j + k + 1)
            k = 0
    start = min(i, j)
    return tuple(doubled[start:start+n])


class OutlinePen(BasePen):
    """Decompose components and implicit quadratic points before hashing contours."""
    def __init__(self,glyphs,em):
        super().__init__(glyphs)
        self.em=em
        self.contours=[]
        self.segments=[]

    def point(self, pt):
        return tuple(str(Fraction(value)/self.em) for value in pt)

    def _moveTo(self, start):
        self.start=self.last=self.point(start)
        self.segments=[]

    def _lineTo(self, end):
        end=self.point(end)
        self.segments.append(('l',self.last,end))
        self.last=end

    def _qCurveToOne(self, control, end):
        end=self.point(end)
        self.segments.append(('q',self.last,self.point(control),end))
        self.last=end

    def _curveToOne(self, a, b, end):
        end=self.point(end)
        self.segments.append(('c',self.last,self.point(a),self.point(b),end))
        self.last=end

    def _closePath(self):
        if self.last != self.start:
            self.segments.append(('l',self.last,self.start))
        self.contours.append(canonical_cycle(self.segments))


def check_container(raw, filename):
    """Check declared byte ranges before fontTools lazily reads individual tables."""
    def require_size(size, field):
        if size > len(raw):
            raise ValueError(f'{filename}: truncated {field} (need {size} bytes, got {len(raw)})')

    require_size(12, 'font header')
    signature = raw[:4]
    if signature in (b'wOFF', b'wOF2'):
        require_size(44 if signature == b'wOFF' else 48, 'web font header')
        declared_length = int.from_bytes(raw[8:12], 'big')
        if declared_length != len(raw):
            raise ValueError(f'{filename}: web font declares {declared_length} bytes, got {len(raw)}')
    elif signature in (b'\x00\x01\x00\x00', b'true', b'OTTO', b'typ1'):
        count = int.from_bytes(raw[4:6], 'big')
        end = 12 + 16 * count
        require_size(end, 'table directory')
        for tag, _, offset, length in struct.iter_unpack('>4sIII', raw[12:end]):
            require_size(offset + length, f'{tag.decode("ascii", "replace")} table')


class Font:
    def __init__(self,path,hb,stack):
        self.path=Path(path)
        raw=self.path.read_bytes()
        check_container(raw, self.path.name)
        self.sha=hashlib.sha256(raw).hexdigest()
        self.tt=stack.enter_context(TTFont(io.BytesIO(raw),recalcTimestamp=False))
        unsupported=set(self.tt.keys()) & {'fvar','COLR','CBDT','sbix','SVG ','EBDT'}
        if 'glyf' not in self.tt or unsupported:
            raise ValueError(f'{self.path.name}: expected static monochrome TrueType glyf outlines')
        self.em=self.tt['head'].unitsPerEm
        if not 16 <= self.em <= 16384:
            raise ValueError(f'{self.path.name}: invalid unitsPerEm')
        if self.tt.flavor:
            self.tt.flavor=None
            decoded=io.BytesIO()
            self.tt.save(decoded)
            raw=decoded.getvalue()
        self.hb=hb
        self.font=hb.open_font(raw)
        stack.callback(hb.destroy['font'],self.font)
        self.glyphs=self.tt.getGlyphSet()
        self.shapes={}

    def geometry(self,gid):
        if gid not in self.shapes:
            glyph=self.glyphs[self.tt.getGlyphName(gid)]
            outline=OutlinePen(self.glyphs,self.em)
            glyph.draw(outline)
            stable=json.dumps(sorted(outline.contours),separators=(',',':')).encode()
            svg=SVGPathPen(self.glyphs)
            glyph.draw(svg)
            bounds=BoundsPen(self.glyphs)
            glyph.draw(bounds)
            self.shapes[gid]=(hashlib.sha256(stable).hexdigest(),svg.getCommands(),bounds.bounds)
        return self.shapes[gid]

    def shape(self,row):
        out=[]
        for gid,cluster,pos in self.hb.run(self.font,row):
            out.append(dict(gid=gid,cluster=cluster,outline=self.geometry(gid)[0],
                            pos_em=[str(Fraction(value,self.em)) for value in pos]))
        return out

    def meta(self):
        return dict(filename=self.path.name,sha256=self.sha,units_per_em=self.em,
                    glyphs=len(self.tt.getGlyphOrder()))


def load_rows(path):
    keys=['id','text','script','language','direction','features']
    seen=set()
    rows=[]
    with Path(path).open(encoding='utf-8-sig', newline='') as src:
        reader=csv.DictReader(src,delimiter='\t',strict=True)
        if reader.fieldnames != keys:
            raise ValueError('expected TSV columns: '+' '.join(keys))
        for row in reader:
            line=reader.line_num
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f'line {line}: expected six fields')
            if not row['id'].strip() or row['id'] in seen:
                raise ValueError(f'line {line}: missing or duplicate ID')
            if not row['text'] or any(ord(ch)<32 for ch in row['text']):
                raise ValueError(f'line {line}: expected non-empty single-line text')
            if not re.fullmatch('[A-Za-z]{4}',row['script']) or row['direction'] not in ('ltr','rtl'):
                raise ValueError(f'line {line}: invalid script or horizontal direction')
            if not re.fullmatch(r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*',row['language']):
                raise ValueError(f'line {line}: expected language tag')
            feat={}
            for spec in (row['features'].split(',') if row['features'] else []):
                match=re.fullmatch(r'([A-Za-z0-9]{4})=(\d{1,5})',spec,flags=re.ASCII)
                if not match or match[1] in feat or int(match[2]) > 65535:
                    raise ValueError(f'line {line}: invalid feature {spec!r}')
                feat[match[1]]=int(match[2])
            row['features']=feat
            rows.append(row)
            seen.add(row['id'])
    if not rows:
        raise ValueError('empty corpus')
    return rows


def spans(stream,text_length):
    starts=sorted({g['cluster'] for g in stream} | {0,text_length})
    groups={key:[] for key in starts}
    for glyph in stream:
        groups[glyph['cluster']].append(glyph)
    return starts,groups


def compare(source,candidate,text):
    a,ga=spans(source,len(text))
    b,gb=spans(candidate,len(text))
    anchors=sorted(set(a) & set(b))
    diffs=[]
    for lo,hi in zip(anchors,anchors[1:]):
        left=[g for c in range(lo,hi) for g in ga.get(c,())]
        right=[g for c in range(lo,hi) for g in gb.get(c,())]
        reasons=[]
        if any(g['gid']==0 for g in left): reasons.append('source_notdef')
        if any(g['gid']==0 for g in right): reasons.append('candidate_notdef')
        if [g['cluster'] for g in left] != [g['cluster'] for g in right]:
            reasons.append('cluster_layout')
        if [g['outline'] for g in left] != [g['outline'] for g in right]:
            reasons.append('outline')
        if len(left) == len(right):
            for name,sl in [('advance',slice(0,2)),('offset',slice(2,4))]:
                if [g['pos_em'][sl] for g in left] != [g['pos_em'][sl] for g in right]:
                    reasons.append(name)
        else:
            def net_advance(group):
                return tuple(sum(Fraction(g['pos_em'][i]) for g in group) for i in (0,1))
            if net_advance(left) != net_advance(right):
                reasons.append('advance')
        if reasons:
            diffs.append(dict(span=[lo,hi],text=text[lo:hi],reasons=reasons))
    return diffs


def run(source,candidate,corpus,output):
    from report import document
    output=Path(output)
    if os.path.lexists(output):
        raise ValueError(f'output already exists: {output}')
    rows=load_rows(corpus)
    hb=Shaper()
    with ExitStack() as stack:
        fonts=[Font(p,hb,stack) for p in (source,candidate)]
        records=[]
        for row in rows:
            left,right=(font.shape(row) for font in fonts)
            diffs=compare(left,right,row['text'])
            records.append(dict(**row,source=left,candidate=right,differences=diffs,
                                first_difference=diffs[0] if diffs else None))
        blocked=sum(bool(row['differences']) for row in records)
        data=dict(schema=1,harfbuzz=hb.version,fonttools=ft_version,
                  source=fonts[0].meta(),candidate=fonts[1].meta(),
                  corpus_sha256=hashlib.sha256(Path(corpus).read_bytes()).hexdigest(),
                  summary={'total':len(records),'blocked':blocked},rows=records)
        html=document(data,fonts)
        with TemporaryDirectory(dir=output.parent) as staging:
            tmp=Path(staging)/'result'
            tmp.mkdir()
            (tmp/'proof.html').write_text(html,encoding='utf-8')
            (tmp/'report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            tmp.rename(output)
    return data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('source','candidate','corpus','output'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    try:
        data=run(**vars(args))
    except (OSError,ValueError,TTLibError,KeyError,ImportError,csv.Error) as e:
        parser.exit(2,f'glyph-proof: {e}\n')
    total=data['summary']['total']
    blocked=data['summary']['blocked']
    print(f'{total} phrases, {blocked} blocked | {args.output}/proof.html')
    return int(blocked>0)


if __name__ == '__main__':
    sys.exit(main())
