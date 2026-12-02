"""Independent small-board reference: clipped bitmaps with a growing dead margin."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    left: int
    top: int
    rows: tuple

    @classmethod
    def from_cells(cls, cells):
        if not cells:
            return cls(0, 0, ())
        xs, ys = zip(*cells)
        left, right = min(xs), max(xs)
        top, bottom = min(ys), max(ys)
        rows = tuple(bytes((x, y) in cells for x in range(left, right + 1))
                     for y in range(top, bottom + 1))
        return cls(left, top, rows)

    def cells(self):
        return {(self.left + x, self.top + y) for y, row in enumerate(self.rows)
                for x, value in enumerate(row) if value}

    def advance(self):
        if not self.rows:
            return self
        width = len(self.rows[0])
        zero = bytes(width + 4)
        padded = [zero, zero, *(b'\0\0' + row + b'\0\0' for row in self.rows), zero, zero]
        live = set()
        for y in range(1, len(padded) - 1):
            for x in range(1, width + 3):
                nine = sum(sum(row[x-1:x+2]) for row in padded[y-1:y+2])
                if nine == 3 or (nine == 4 and padded[y][x]):
                    live.add((self.left + x - 2, self.top + y - 2))
        return Frame.from_cells(live)


def observe(cells, horizon):
    frame = Frame.from_cells(cells)
    history = []
    for t in range(horizon + 1):
        if not frame.rows:
            return ("extinct", t, None, None, None, None, [])
        for start, other in enumerate(history):
            if other.rows == frame.rows:
                drift = [frame.left - other.left, frame.top - other.top]
                period = t - start
                kind = "spaceship" if any(drift) else ("oscillator" if period > 1 else "still_life")
                return (kind, t, start, period, drift,
                        sorted(map(list, other.cells())), sorted(map(list, frame.cells())))
        history.append(frame)
        if t < horizon:
            frame = frame.advance()
    return ("unknown", horizon, None, None, None, None, None)
