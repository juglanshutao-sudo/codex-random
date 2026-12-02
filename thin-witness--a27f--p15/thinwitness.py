"""Thin a black PBM foreground and write a replayable topology witness."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

SPACE = b" \t\r\n\v\f"
MAX_PIXELS = 1_048_576
MAX_BYTES = 32 << 20


def skip_trivia(data, pos):
    while pos < len(data):
        if data[pos] in SPACE:
            pos += 1
        elif data[pos] == 35:
            end = re.search(rb"[\r\n]", memoryview(data)[pos:])
            pos = pos + end.start() if end else len(data)
        else:
            break
    return pos


def decode(data):
    if len(data) > MAX_BYTES:
        raise ValueError("input exceeds 32 MiB")
    if data[:2] not in (b"P1", b"P4") or data[2:3] not in tuple(bytes([c]) for c in SPACE) + (b"#",):
        raise ValueError("expected a P1 or P4 header")
    pos = 2
    dims = []
    for _ in range(2):
        pos = skip_trivia(data, pos)
        m = re.compile(rb"[0-9]{1,12}").match(data, pos)
        if not m or data[m.end():m.end()+1] not in tuple(bytes([c]) for c in SPACE) + (b"#",):
            raise ValueError("invalid PBM dimensions or missing delimiter")
        dims.append(int(m.group()))
        pos = m.end()
    w, h = dims
    if min(w, h) < 1 or w*h > MAX_PIXELS:
        raise ValueError("dimensions require 1..1048576 pixels")
    image = Bitmap(w, h)
    if data[:2] == b"P1":
        for index in range(w*h):
            pos = skip_trivia(data, pos)
            if data[pos:pos+1] not in (b"0", b"1"):
                raise ValueError("invalid or truncated P1 raster")
            y, x = divmod(index, w)
            image.pixels[image.index(x, y)] = data[pos] - 48
            pos += 1
        if pos < len(data) and data[pos] not in SPACE and data[pos] != 35:
            raise ValueError("P1 raster ends inside a token")
    else:
        if data[pos] == 35:
            while pos < len(data) and data[pos] not in (10, 13):
                pos += 1
            if pos == len(data):
                raise ValueError("P4 header comment lacks a separator")
        row_bytes = (w+7)//8
        size = row_bytes*h
        separator = 2 if data[pos:pos+2] == b"\r\n" and len(data)-pos-2 == size else 1
        start = pos+separator
        if len(data)-start != size:
            raise ValueError("expected a single exact-length P4 raster")
        for y in range(h):
            for x in range(w):
                image.pixels[image.index(x, y)] = (data[start+y*row_bytes+x//8] >> (7-x%8)) & 1
    return image


class Bitmap:
    def __init__(self, width, height):
        self.w, self.h = width, height
        self.stride = width+2
        self.pixels = bytearray(self.stride*(height+2))
        s = self.stride
        self.neighbors = (-s, -s+1, 1, s+1, s, s-1, -1, -s-1)

    def index(self, x, y):
        return (y+1)*self.stride + x+1

    def rows(self):
        for y in range(self.h):
            yield range(self.index(0, y), self.index(self.w, y))

    def pbm(self):
        packed = bytearray(((self.w+7)//8)*self.h)
        for y, row in enumerate(self.rows()):
            for x, i in enumerate(row):
                if self.pixels[i]:
                    packed[y*((self.w+7)//8)+x//8] |= 128 >> (x % 8)
        return f"P4\n{self.w} {self.h}\n".encode()+packed


def metrics(image):
    cells = image.pixels
    s = image.stride
    seen = bytearray(len(cells))
    seen[:s] = seen[-s:] = b"\x02"*s
    for y in range(1, image.h+1):
        seen[y*s] = seen[(y+1)*s-1] = 2
    foreground = holes = endpoints = 0
    for row in image.rows():
        for i in row:
            if cells[i] and sum(cells[i+d] for d in image.neighbors) == 1:
                endpoints += 1
            if seen[i]:
                continue
            color = cells[i]
            offsets = image.neighbors if color else (-s, 1, s, -1)
            foreground += color
            seen[i] = 1
            todo = [i]
            edge = False
            while todo:
                at = todo.pop()
                for d in offsets:
                    near = at+d
                    if seen[near] == 2:
                        edge = True
                    elif not seen[near] and cells[near] == color:
                        seen[near] = 1
                        todo.append(near)
            if not color and not edge:
                holes += 1
    return dict(pixels=cells.count(1), components=foreground, holes=holes, endpoints=endpoints)


def deletable(mask, phase):
    n, ne, e, se, s, sw, w, nw = [bool(mask & (1 << i)) for i in range(8)]
    crossings = sum((not a) and (b or c) for a,b,c in
                    ((n,ne,e),(e,se,s),(s,sw,w),(w,nw,n)))
    neighbors = min(sum((nw or n,ne or e,se or s,sw or w)),
                    sum((n or ne,e or se,s or sw,w or nw)))
    blocked = ((s or sw or not nw) and w) if phase == 0 else ((n or ne or not se) and e)
    return crossings == 1 and 2 <= neighbors <= 3 and not blocked


TABLE = tuple(tuple(deletable(mask, phase) for mask in range(256)) for phase in range(2))


def candidates(image, phase):
    pixels = image.pixels
    offsets = image.neighbors
    remove = []
    for row in image.rows():
        for i in row:
            if pixels[i]:
                mask = sum(pixels[i+d] << bit for bit,d in enumerate(offsets))
                if TABLE[phase][mask]:
                    remove.append(i)
    return remove


def runs(image, indices):
    result = []
    for idx in indices:
        y, x = divmod(idx, image.stride)
        x, y = x-1, y-1
        if result and result[-1][0] == y and result[-1][2] == x:
            result[-1][2] += 1
        else:
            result.append([y,x,x+1])
    return result


def digest(image):
    return hashlib.sha256(image.pbm()).hexdigest()


def thin(image):
    initial = current = metrics(image)
    report = dict(schema=2, algorithm="Guo-Hall, clockwise N-first, west guard first",
                  adjacency=dict(foreground=8, background=4, exterior="white"),
                  size=[image.w,image.h], input_p4_sha256=digest(image), before=initial, steps=[])
    iteration = 0
    while True:
        iteration += 1
        removed = 0
        for phase in range(2):
            indices = candidates(image, phase)
            if indices:
                for i in indices:
                    image.pixels[i] = 0
                current = metrics(image)
                if any(current[key] != initial[key] for key in ("components","holes")):
                    raise ValueError("topology changed during thinning")
            removed += len(indices)
            report["steps"].append(dict(round=iteration, phase=phase, removed=len(indices),
                                        runs=runs(image, indices), after=current))
        if not removed:
            break
    report.update(after=current, output_p4_sha256=digest(image))
    return report


def source_bytes(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES+1)
    if len(data) > MAX_BYTES:
        raise ValueError("input exceeds 32 MiB")
    return data


def create_bundle(source, target):
    if target.exists():
        raise ValueError("output directory already exists")
    data = source_bytes(source)
    image = decode(data)
    report = thin(image)
    report["source_file_sha256"] = hashlib.sha256(data).hexdigest()
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".thin-witness-") as temp:
        stage = Path(temp)/"result"
        stage.mkdir()
        (stage/"skeleton.pbm").write_bytes(image.pbm())
        (stage/"witness.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
        stage.rename(target)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="single black-foreground PBM")
    parser.add_argument("output", type=Path, help="new result directory")
    args = parser.parse_args()
    try:
        report = create_bundle(args.input, args.output)
    except (ValueError, OSError) as err:
        parser.exit(2, f"thinwitness: {err}\n")
    a, b = report["before"], report["after"]
    print(f"{a['pixels']} -> {b['pixels']} black pixels; {b['components']} components, "
          f"{b['holes']} holes, {b['endpoints']} endpoints. {args.output}")


if __name__ == "__main__":
    main()
