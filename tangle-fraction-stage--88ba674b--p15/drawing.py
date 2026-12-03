"""Planar rope projections. Coordinates use a top-down view in square units."""
from dataclasses import dataclass

STATIONS = ("NW", "NE", "SE", "SW")
START = ("A", "D", "C", "B")
ROPE = {"A": "AD", "D": "AD", "B": "BC", "C": "BC"}
INK = {"AD": "#126268", "BC": "#ac4a25"}


@dataclass
class Strand:
    rope: str
    points: list


@dataclass
class Crossing:
    step: int
    over: str
    under: str
    at: tuple


class Diagram:
    def __init__(self):
        self.width = self.height = 8
        self.holders = dict(zip(STATIONS, START))
        self.strands = [Strand("AD", [(0, 0), (8, 0)]),
                        Strand("BC", [(0, 8), (8, 8)])]
        self.crossings = []

    def rotate(self):
        w = self.width
        for strand in self.strands:
            strand.points = [(y, w - x) for x, y in strand.points]
        for crossing in self.crossings:
            x, y = crossing.at
            crossing.at = (y, w - x)
        a, d, c, b = (self.holders[s] for s in STATIONS)
        self.holders = dict(zip(STATIONS, (d, c, b, a)))
        self.width, self.height = self.height, self.width

    def swap(self, step, reverse=False):
        w, h = self.width, self.height
        mid = h / 2
        upper, lower = self.holders["NE"], self.holders["SE"]
        # The two diagonal center segments meet only at (w+2,mid).
        # Split the lower passage on either side. A gap survives monochrome print.
        for top, holder in ((True, upper), (False, lower)):
            sign = 1 if top else -1
            src, dst = (0, h) if top else (h, 0)
            lead = [(w, src), (w+1, src), (w+1, mid-sign)]
            tail = [(w+3, mid+sign), (w+3, dst), (w+4, dst)]
            if top != reverse:
                self.strands.append(Strand(ROPE[holder], lead + tail))
            else:
                self.strands.append(Strand(ROPE[holder], lead + [(w+1.55, mid-.45*sign)]))
                self.strands.append(Strand(ROPE[holder], [(w+2.45, mid+.45*sign)] + tail))
        over, under = (lower, upper) if reverse else (upper, lower)
        self.crossings.append(Crossing(step, over, under, (w+2, mid)))
        self.holders["NE"], self.holders["SE"] = lower, upper
        self.width += 4

    def apply(self, step, command):
        if command == "ROTATE":
            self.rotate()
        elif command in {"SWAP", "BACKSWAP"}:
            self.swap(step, command == "BACKSWAP")
        else:
            raise ValueError(f"未知投影动作 {command}")

    def match_holders(self, holders):
        """Relabel a representative using actual people at its fixed stations."""
        if set(holders) != set(STATIONS) or set(holders.values()) != set(START):
            raise ValueError("四个站位需分别对应 A、B、C、D")
        rename = {self.holders[s]: holders[s] for s in STATIONS}
        recolor = {}
        for pair in ("AD", "BC"):
            first, second = (ROPE[rename[end]] for end in pair)
            if first != second:
                raise ValueError("标准图与原图的绳端配对不一致")
            recolor[pair] = first
        for strand in self.strands:
            strand.rope = recolor[strand.rope]
        for crossing in self.crossings:
            crossing.over = rename[crossing.over]
            crossing.under = rename[crossing.under]
        self.holders = dict(holders)

    def svg(self):
        # Use physical dimensions to preserve detail when opening the SVG on its own.
        w, h = self.width, self.height
        padding = 3.6
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" role="img" '
                 f'aria-label="四端点绳图，共 {len(self.crossings)} 个投影交叉" '
                 f'viewBox="{-padding} {-padding} {w+2*padding} {h+2*padding}" '
                 f'width="{(w+2*padding)*16:g}" height="{(h+2*padding)*16:g}">',
                 '<title>绳端字母表示持绳者。交叉处，连续线从断开的线段上方越过。</title>']
        for s in self.strands:
            points = " ".join(f"{x:g},{y:g}" for x, y in s.points)
            parts.append(f'<polyline data-rope="{s.rope}" points="{points}" fill="none" '
                         f'stroke="{INK[s.rope]}" stroke-width=".32" '
                         'stroke-linecap="round" stroke-linejoin="round"/>')
        for station, (x, y) in zip(STATIONS, [(0, 0), (w, 0), (w, h), (0, h)]):
            holder = self.holders[station]
            parts.append(f'<circle cx="{x}" cy="{y}" r=".42" fill="{INK[ROPE[holder]]}"/>')
            ty = y - .9 if y == 0 else y + 1.65
            parts.append(f'<text x="{x}" y="{ty}" text-anchor="middle" fill="#18302e" '
                         f'font-family="sans-serif" font-size="1.17" font-weight="650">'
                         f'{station}·{holder}</text>')
        return "".join(parts) + "</svg>"


def draw(commands):
    diagram = Diagram()
    for i, command in enumerate(commands, 1):
        diagram.apply(i, command)
    return diagram
