"""Frame Relay — lossless FITS detector cutouts, Python 3.10+."""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

BLOCK = 2880
DEPTHS = {8, 16, 32, 64, -32, -64}
SAFE_META = "BUNIT BSCALE BZERO BLANK OBJECT INSTRUME TELESCOP OBSERVER ORIGIN DATE-OBS EXPTIME FILTER BTYPE CUNIT1 CUNIT2".split()

def need(condition, message):
    if not condition:
        raise ValueError(message)

def integer(h, k, default=None):
    v = h.get(k, default)
    need(isinstance(v, str) and re.fullmatch(r'[+-]?[0-9]+', v), f"Invalid integer {k}")
    return int(v)

def number(h, k, default=None):
    v = h.get(k, default)
    need(isinstance(v, str) and re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[DEde][+-]?\d+)?', v), f"Invalid number {k}")
    exponent = re.search(r'[DEde]([+-]?\d+)', v)
    need(not exponent or abs(int(exponent[1])) <= 308, f"Unsupported exponent in {k}")
    return Fraction(v.upper().replace('D', 'E'))

def string(h, k, default="''"):
    v = h.get(k, default)
    need(re.fullmatch("'(?:''|[^'])*'", v), f"Invalid string {k}")
    return v[1:-1].replace("''", "'").rstrip()

def value(card):
    raw = card[10:]
    if raw.lstrip().startswith("'"):
        match = re.match(r"\s*('(?:[^']|'')*')\s*(?:/.*)?$", raw)
        need(match, "Invalid quoted FITS card")
        return match[1]
    return raw.split('/', 1)[0].strip()

@dataclass
class HDU:
    header: dict
    kind: str
    offset: int
    size: int
    axes: list
    bitpix: int

def scan(f):
    total = f.seek(0, 2)
    f.seek(0)
    units = []
    while f.tell() < total:
        h = {}
        blocks = 0
        done = False
        while not done:
            chunk = f.read(BLOCK)
            need(len(chunk) == BLOCK, "Truncated header")
            blocks += 1
            need(blocks <= 512, "Header exceeds 512 blocks")
            for start in range(0, BLOCK, 80):
                card = chunk[start:start+80].decode('ascii')
                k = card[:8].strip()
                if k == 'END':
                    done = True
                    break
                if card[8:10] == '= ':
                    need(k not in h, f"Duplicate keyword {k}")
                    h[k] = value(card)
        if units:
            kind = string(h, 'XTENSION')
            need(kind in ('IMAGE', 'BINTABLE', 'TABLE'), f"Unsupported extension {kind}")
        else:
            need(h.get('SIMPLE') == 'T', "Missing SIMPLE primary header")
            kind = 'PRIMARY'
        bitpix, n = integer(h, 'BITPIX'), integer(h, 'NAXIS')
        need(bitpix in DEPTHS and 0 <= n <= 999, "Invalid BITPIX or NAXIS")
        axes = [integer(h, f'NAXIS{i+1}') for i in range(n)]
        extra, groups = integer(h, 'PCOUNT', '0'), integer(h, 'GCOUNT', '1')
        need(all(a >= 0 for a in axes) and extra >= 0 and groups >= 1, "Negative axis/count")
        need(h.get('GROUPS', 'F') == 'F', "Random groups unsupported")
        if kind in ('PRIMARY', 'IMAGE'):
            need(extra == 0 and groups == 1, "Image has nonstandard group parameters")
        size = abs(bitpix)//8 * groups * ((math.prod(axes) if axes else 0) + extra)
        offset = f.tell()
        end = offset + ((size + BLOCK - 1)//BLOCK)*BLOCK
        need(end <= total, "Truncated data or FITS padding")
        f.seek(end)
        units.append(HDU(h, kind, offset, size, axes, bitpix))
    need(units, "Empty input")
    return units

def decimal(v):
    v = Fraction(v)
    d, twos, fives = v.denominator, 0, 0
    while d % 2 == 0:
        twos += 1
        d //= 2
    while d % 5 == 0:
        fives += 1
        d //= 5
    need(d == 1, "Nonterminating FITS decimal")
    places = max(twos, fives)
    digits = str(abs(v.numerator) * 2**(places-twos) * 5**(places-fives)).zfill(places+1)
    s = digits if not places else digits[:-places] + '.' + digits[-places:]
    if places:
        s = s.rstrip('0').rstrip('.')
    return ('-' if v < 0 else '') + s

def card_number(value):
    """Choose an exact spelling for the 70-character FITS value field."""
    fixed = decimal(value)
    if len(fixed) <= 70:
        return fixed
    sign = '-' if value < 0 else ''
    whole, _, fraction = fixed.lstrip('-').partition('.')
    digits = (whole + fraction).lstrip('0')
    significant = digits.rstrip('0')
    # value = signed significant integer times 10**scale.
    scale = len(digits) - len(significant) - len(fraction)
    # A short integer mantissa is usually enough. Moving its decimal point
    # can keep the exponent in the supported range near the input boundary.
    candidates = []
    for places in range(len(significant)):
        exponent = scale + places
        if abs(exponent) <= 308:
            split = len(significant) - places
            mantissa = significant[:split]
            if places:
                mantissa += '.' + significant[split:]
            candidates.append(f'{sign}{mantissa}E{exponent}')
    # A product can have a positive scale over 308 yet a shifted integer
    # mantissa can still fit in one card with exponent +308.
    if scale > 308:
        candidates.append(sign + significant + '0'*(scale-308) + 'E308')
    if scale + len(significant) <= -308:
        leading = -(scale + len(significant) + 308)
        candidates.append(sign + '.' + '0'*leading + significant + 'E-308')
    return min([fixed, *candidates], key=len)

@dataclass
class Frame:
    ref: tuple
    val: tuple
    cd: tuple

    def world(self, point):
        dx, dy = (p-r for p,r in zip(point, self.ref))
        a,b,c,d = self.cd
        return (self.val[0]+a*dx+b*dy, self.val[1]+c*dx+d*dy)

    def pixel(self, world):
        a,b,c,d = self.cd
        x,y = (w-v for w,v in zip(world, self.val))
        det = a*d-b*c
        return (self.ref[0]+(d*x-b*y)/det, self.ref[1]+(a*y-c*x)/det)

def frame(h):
    need(all(string(h,'CTYPE'+i) == 'LINEAR' for i in '12'), "Requires explicit LINEAR detector axes")
    need(integer(h, 'WCSAXES', '2') == 2, "Requires two WCS axes")
    def permitted(k):
        return (k in {'WCSAXES','WCSNAME'} or
                re.fullmatch(r'(?:CRPIX|CRVAL|CTYPE|CDELT|CUNIT|CNAME)[12]|(?:PC|CD)[12]_[12]',k))
    for k in h:
        coordinate = re.match(r'^(?:WCS|CRPIX|CRVAL|CTYPE|CDELT|CUNIT|CNAME|CROTA|PC\d|CD\d|PV\d|PS\d|CPDIS|CQDIS|D2IM|DET2IM|DP\d|DQ\d|A_|B_|AP_|BP_|LTM|LTV)',k)
        need(not coordinate or permitted(k), f"Unsupported coordinate keyword {k}")
    keys = [(i,j) for i in (1,2) for j in (1,2)]
    if any(f'CD{i}_{j}' in h for i,j in keys):
        need(not any(f'PC{i}_{j}' in h for i,j in keys) and not any('CDELT'+i in h for i in '12'), "Mixed CD and PC/CDELT")
        matrix = tuple(number(h, f'CD{i}_{j}', '0') for i,j in keys)
    else:
        matrix = tuple(number(h, f'CDELT{i}', '1')*number(h, f'PC{i}_{j}', str(int(i==j))) for i,j in keys)
    a,b,c,d = matrix
    need(a*d != b*c, "Singular calibration")
    return Frame(tuple(number(h,'CRPIX'+i) for i in '12'), tuple(number(h,'CRVAL'+i) for i in '12'),matrix)

def header(fields):
    out = []
    for k,v in fields.items():
        line = f'{k:8}= {v:>20}' if not v.startswith("'") else f'{k:8}= {v}'
        need(len(line) <= 80, f"Cannot encode {k} exactly")
        out.append(line.ljust(80))
    raw = (''.join(out) + 'END'.ljust(80)).encode('ascii')
    return raw+b' '*(-len(raw)%BLOCK)

def selection(section, dims):
    match = re.fullmatch(r'(\d+):(\d+),(\d+):(\d+)', section)
    need(match, "Expected X1:X2,Y1:Y2 in one-based inclusive coordinates")
    x,z,y,w = map(int,match.groups())
    need(1<=min(x,z)<=max(x,z)<=dims[0] and 1<=min(y,w)<=max(y,w)<=dims[1], "Section outside image")
    return x,z,y,w

def cut(src, units, index, section, output):
    need(0 <= index < len(units), "HDU index out of range")
    hdu = units[index]
    need(hdu.kind in ('PRIMARY','IMAGE') and len(hdu.axes)==2, "Select an uncompressed 2D IMAGE")
    x,z,y,w = selection(section,hdu.axes)
    sx,sy = (1 if z>=x else -1), (1 if w>=y else -1)
    width,height = abs(z-x)+1,abs(w-y)+1
    original = frame(hdu.header)
    a,b,c,d = original.cd
    mapped = Frame((1+sx*(original.ref[0]-x),1+sy*(original.ref[1]-y)), original.val, (a*sx,b*sy,c*sx,d*sy))
    fields = dict(SIMPLE='T', BITPIX=str(hdu.bitpix), NAXIS='2', NAXIS1=str(width), NAXIS2=str(height))
    for k in SAFE_META:
        if k in hdu.header:
            fields[k]=hdu.header[k]
    fields.update(CTYPE1="'LINEAR'", CTYPE2="'LINEAR'")
    for i in range(2):
        fields[f'CRPIX{i+1}']=card_number(mapped.ref[i])
        fields[f'CRVAL{i+1}']=card_number(mapped.val[i])
        for j in range(2):
            fields[f'CD{i+1}_{j+1}']=card_number(mapped.cd[2*i+j])
    need(not output.exists(), f"Destination already exists: {output}")
    bpp = abs(hdu.bitpix)//8
    first = min(x,z)-1
    digest = hashlib.sha256()
    with tempfile.NamedTemporaryFile(dir=output.parent) as tmp:
        tmp.write(header(fields))
        for row in range(y,w+sy,sy):
            src.seek(hdu.offset+((row-1)*hdu.axes[0]+first)*bpp)
            data = src.read(width*bpp)
            need(len(data)==width*bpp, "Short pixel row")
            if sx<0:
                # Reverse pixels without changing byte order within a sample.
                ordered = bytearray(len(data))
                for byte in range(bpp):
                    ordered[byte::bpp] = data[byte::bpp][::-1]
                data = ordered
            digest.update(data)
            tmp.write(data)
        tmp.write(b'\0'*(-(width*height*bpp)%BLOCK))
        tmp.flush()
        tmp.seek(0)
        result = scan(tmp)[0]
        reopened = frame(result.header)
        checks = []
        for p,q in sorted({(1,1),(width,1),(1,height),(width,height),((width+1)//2,(height+1)//2)}):
            src_point = (x+sx*(p-1), y+sy*(q-1))
            world = original.world(src_point)
            need(reopened.world((p,q)) == world and reopened.pixel(world)==(p,q), "Coordinate verification failed")
            checks.append(dict(pixel=[p,q],source=list(src_point),world=list(map(decimal,world))))
        os.link(tmp.name, output)
    return dict(hdu=index, section=section, shape=[width,height], pixel_sha256=digest.hexdigest(), checks=checks)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command',required=True)
    both = [commands.add_parser('inventory'),commands.add_parser('cut')]
    for sub in both:
        sub.add_argument('input',type=Path)
    both[1].add_argument('section')
    both[1].add_argument('output',type=Path)
    both[1].add_argument('--hdu',type=int, default=0)
    args = parser.parse_args()
    with args.input.open('rb') as src:
        units = scan(src)
        if args.command=='inventory':
            result=[dict(index=i,kind=u.kind,name=string(u.header,'EXTNAME'),shape=u.axes,bitpix=u.bitpix,data_offset=u.offset,data_bytes=u.size) for i,u in enumerate(units)]
        else:
            result=cut(src,units,args.hdu,args.section,args.output)
    print(json.dumps(result,indent=2))

if __name__ == '__main__':
    try:
        main()
    except (ValueError,OSError) as exc:
        sys.exit(f'frame-relay: {exc}')
