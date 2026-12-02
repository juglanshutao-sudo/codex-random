"""Read SF2 zone mapping metadata. All record positions are zero based."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from html import escape
import json
import mmap
from pathlib import Path
import struct
import sys


class FormatError(ValueError):
    pass


def chunks(data, start, end):
    while start < end:
        if start + 8 > end:
            raise FormatError("truncated RIFF chunk header")
        tag, size = struct.unpack_from("<4sI", data, start)
        left = start + 8
        right = left + size
        start = right + size % 2
        if start > end:
            raise FormatError(f"{tag!r} exceeds parent")
        yield tag, left, right


FORMATS = {b"phdr": "<20sHHHIII", b"pbag": "<HH", b"pgen": "<HH",
           b"pmod": "<HHhHH", b"inst": "<20sH", b"ibag": "<HH",
           b"igen": "<HH", b"imod": "<HHhHH", b"shdr": "<20sIIIIIBbHH"}


def read_hydra(data):
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"sfbk":
        raise FormatError("expected an RIFF sfbk file")
    if struct.unpack_from("<I", data, 4)[0] != len(data) - 8:
        raise FormatError("RIFF size does not match file length")
    groups = {}
    for tag, left, right in chunks(data, 12, len(data)):
        if tag == b"LIST" and data[left:left + 4] == b"pdta":
            if groups:
                raise FormatError("multiple pdta lists")
            for field, a, b in chunks(data, left + 4, right):
                if field not in FORMATS:
                    continue
                if field in groups:
                    raise FormatError(f"duplicate {field!r}")
                fmt = struct.Struct(FORMATS[field])
                if not b-a or (b-a) % fmt.size:
                    raise FormatError(f"invalid record length in {field!r}")
                groups[field] = list(fmt.iter_unpack(data[a:b]))
    if groups.keys() != FORMATS.keys():
        raise FormatError("incomplete SoundFont hydra")
    return groups


def name(raw):
    return raw.split(b"\x00", 1)[0].decode("latin-1")


def check_offsets(indices, end, label):
    if indices[0] != 0 or indices[-1] != end or any(a > b for a, b in zip(indices, indices[1:])):
        raise FormatError(f"inconsistent {label} offsets or terminal record")


@dataclass(frozen=True)
class Zone:
    bag: int
    target: int
    key: tuple
    velocity: tuple


def split_zones(headers, column, bags, gens, mods, link, target_count):
    offsets = [header[column] for header in headers]
    check_offsets(offsets, len(bags)-1, "bag")
    check_offsets([bag[0] for bag in bags], len(gens)-1, "generator")
    check_offsets([bag[1] for bag in bags], len(mods)-1, "modulator")
    result = []
    for first, last in zip(offsets, offsets[1:]):
        global_ranges = {}
        local = []
        for i in range(first, last):
            rules = {}
            target = None
            records = gens[bags[i][0]:bags[i+1][0]]
            for k, (op, amount) in enumerate(records):
                if op in (43, 44):
                    lo, hi = amount & 255, amount >> 8
                    if op in rules or not 0 <= lo <= hi <= 127:
                        raise FormatError(f"bag {i}: duplicate or invalid range")
                    rules[op] = (lo, hi)
                if op == link:
                    if k != len(records)-1 or amount >= target_count:
                        raise FormatError(f"bag {i}: invalid terminal link {amount}")
                    target = amount
            if target is None:
                if i != first:
                    raise FormatError(f"bag {i}: missing local zone link")
                global_ranges = rules
            else:
                ranges = global_ranges | rules
                local.append(Zone(i, target, ranges.get(43,(0,127)), ranges.get(44,(0,127))))
        result.append(local)
    return result


@dataclass(frozen=True)
class Region:
    preset_bag: int
    instrument_id: int
    instrument: str
    instrument_bag: int
    sample_id: int
    sample: str
    key: tuple
    velocity: tuple


class Bank:
    def __init__(self, path):
        with open(path, "rb") as file:
            if not file.read(1):
                raise FormatError("empty file")
            with mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
                h = read_hydra(data)
        self.presets = [(bank, prog, name(raw)) for raw, prog, bank, *_ in h[b"phdr"][:-1]]
        self.instruments = [name(row[0]) for row in h[b"inst"][:-1]]
        self.samples = [name(row[0]) for row in h[b"shdr"][:-1]]
        self.pzones = split_zones(h[b"phdr"], 3, h[b"pbag"], h[b"pgen"], h[b"pmod"], 41, len(self.instruments))
        self.izones = split_zones(h[b"inst"], 1, h[b"ibag"], h[b"igen"], h[b"imod"], 53, len(self.samples))

    def regions(self, index):
        for p in self.pzones[index]:
            for i in self.izones[p.target]:
                key = max(p.key[0], i.key[0]), min(p.key[1], i.key[1])
                vel = max(1, p.velocity[0], i.velocity[0]), min(p.velocity[1], i.velocity[1])
                if key[0] <= key[1] and vel[0] <= vel[1]:
                    yield Region(p.bag, p.target, self.instruments[p.target], i.bag,
                                 i.target, self.samples[i.target], key, vel)


def grid(regions):
    """2-D difference table counts paths in O(zones + 128²)."""
    a = [[0]*129 for _ in range(129)]
    for r in regions:
        l, h = r.key
        b, t = r.velocity
        a[b][l] += 1
        a[t+1][l] -= 1
        a[b][h+1] -= 1
        a[t+1][h+1] += 1
    rows = []
    for v in range(1,128):
        subtotal = 0
        row = []
        for key in range(128):
            subtotal += a[v][key]
            row.append(subtotal + (rows[-1][key] if rows else 0))
        rows.append(row)
    return rows


def matches(regions, key, velocity):
    return [r for r in regions if r.key[0] <= key <= r.key[1]
            and r.velocity[0] <= velocity <= r.velocity[1]]


def coverage_exceptions(rows):
    """Run-length encode each row, extending identical exceptional runs vertically."""
    active = {}
    finished = []
    for velocity, row in enumerate(rows, 1):
        current = {}
        key = 0
        while key < 128:
            depth = row[key]
            end = key + 1
            while end < 128 and row[end] == depth:
                end += 1
            run = (key, end - 1, depth)
            if depth != 1:
                current[run] = active.pop(run, velocity)
            key = end
        for (low, high, depth), first in active.items():
            finished.append(dict(key=[low, high], velocity=[first, velocity - 1], paths=depth))
        active = current
    for (low, high, depth), first in active.items():
        finished.append(dict(key=[low, high], velocity=[first, 127], paths=depth))
    return finished


def ladder(regions, key):
    """Partition velocities by exact identity of active regions, retaining silent bands."""
    cuts = {1, 128}
    paths = [(index, r) for index, r in enumerate(regions) if r.key[0] <= key <= r.key[1]]
    for _, region in paths:
        cuts.update((region.velocity[0], region.velocity[1] + 1))
    edges = sorted(cuts)
    return [dict(velocity=[a, b-1],
                 region_ids=[i for i, r in paths if r.velocity[0] <= a <= r.velocity[1]])
            for a, b in zip(edges, edges[1:])]


def diagram(rows, title):
    colors = ["#eeeae1", "#478e83", "#f1be64", "#d87841", "#843c57"]
    printable = ''.join(c for c in title if ord(c)>=32)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 566">',
             '<rect width="760" height="566" fill="#faf8f2"/>',
             '<g font-family="sans-serif" fill="#242c2d">',
             f'<text x="58" y="38" font-size="23">{escape(printable)}</text>',
             '<text x="58" y="62" font-size="14">SoundFont zone coverage · active sample paths per note-on</text>']
    for v, row in enumerate(rows, 1):
        x = 0
        while x < 128:
            end = x+1
            color = colors[min(row[x],4)]
            while end < 128 and colors[min(row[end],4)] == color:
                end += 1
            parts.append(f'<rect x="{58+5*x}" y="{80+3*(127-v)}" width="{5*(end-x)}" height="3" fill="{color}"/>')
            x = end
    for k in [0,24,48,72,96,127]:
        parts.append(f'<text x="{58+5*k}" y="480" font-size="12">{k}</text>')
    for v in [1,32,64,96,127]:
        parts.append(f'<text x="47" text-anchor="end" y="{84+3*(127-v)}" font-size="12">{v}</text>')
    parts += ['<text x="58" y="501" font-size="13">MIDI key →</text>',
              '<text transform="translate(15 290) rotate(-90)" font-size="13">Velocity →</text>']
    for i, label in enumerate(["0 · gap","1 · single","2 paths","3 paths","4+ paths"]):
        x = 58 + 130*i
        parts += [f'<rect x="{x}" y="528" width="15" height="15" fill="{colors[i]}"/>',
                  f'<text x="{x+21}" y="540" font-size="12">{label}</text>']
    return "\n".join(parts+['</g></svg>'])


def pair(text):
    try:
        a,b = map(int,text.split(':'))
        return a,b
    except ValueError:
        raise argparse.ArgumentTypeError("expected two integers separated by ':'") from None


def main():
    parser = argparse.ArgumentParser(description="Trace SoundFont preset zones to active sample paths")
    parser.add_argument("bank",type=Path)
    parser.add_argument("--preset",type=pair,metavar="BANK:PROGRAM",help="omit to list presets")
    parser.add_argument("--at",type=pair,metavar="KEY:VELOCITY",help="trace one note-on")
    parser.add_argument("--key", type=int, help="show all velocity layers at one MIDI key")
    parser.add_argument("--svg",type=Path,help="write a printable coverage map")
    args=parser.parse_args()
    try:
        bank=Bank(args.bank)
        if args.preset is None:
            if args.at or args.svg or args.key is not None:
                parser.error("--at, --key and --svg require --preset")
            result=[dict(bank=b,program=p,name=n) for b,p,n in bank.presets]
        else:
            indices=[i for i,(b,p,_) in enumerate(bank.presets) if (b,p)==args.preset]
            if len(indices)!=1:
                raise ValueError(f"expected one preset at {args.preset}, found {len(indices)}")
            i=indices[0]
            regions=list(bank.regions(i))
            rows=grid(regions)
            counts=Counter(v for row in rows for v in row)
            result=dict(preset=bank.presets[i],note_on_cells=128*127,
                        cells_by_path_count=dict(sorted(counts.items())),regions=[asdict(r) for r in regions])
            result["coverage_exceptions"] = coverage_exceptions(rows)
            if args.key is not None:
                if not 0 <= args.key <= 127:
                    raise ValueError("key must be 0..127")
                result["ladder"] = dict(key=args.key, bands=ladder(regions,args.key))
            if args.at:
                k,v=args.at
                if not 0<=k<=127 or not 1<=v<=127:
                    raise ValueError("key must be 0..127 and velocity 1..127")
                result["probe"]=dict(key=k,velocity=v,paths=[asdict(r) for r in matches(regions,k,v)])
            if args.svg:
                if args.svg.resolve()==args.bank.resolve() or (args.svg.exists() and args.svg.samefile(args.bank)):
                    raise ValueError("output must differ from input")
                args.svg.write_text(diagram(rows,bank.presets[i][2]),encoding="utf-8")
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,OSError) as exc:
        parser.exit(2,f"atlas: {exc}\n")


if __name__ == "__main__":
    main()
