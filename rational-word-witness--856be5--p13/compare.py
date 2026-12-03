"""Forward span search. All returned coordinates refer to physical prefix rows."""
from model import ONE, ZERO, axpy, dot, strings


class ForwardBasis:
    def __init__(self, meter):
        self.meter = meter
        self.echelon = []

    def insert(self, raw):
        """Return (is_new, decomposition) in the original, insertion-ordered rows."""
        residual = raw.copy()
        weights = [ZERO] * len(self.echelon)
        for pivot, reduced, coordinates in self.echelon:
            factor = residual[pivot]
            axpy(residual, -factor, reduced, self.meter)
            axpy(weights, factor, coordinates, self.meter)
        pivot = next((j for j, value in enumerate(residual) if value), None)
        if pivot is None:
            return False, weights
        scale = residual[pivot]
        self.meter.use(len(residual) + len(weights) + 1)
        reduced = [self.meter.checked(x / scale) for x in residual]
        coordinates = [self.meter.checked(-x / scale) for x in weights]
        coordinates.append(self.meter.checked(ONE / scale))
        self.echelon.append((pivot, reduced, coordinates))
        return True, [ZERO] * len(weights) + [ONE]


def compare(pair, meter):
    header = {"format": "rww/1", "model_sha256": pair.digest}
    def witness(word):
        return dict(header, status="different", word=word, evaluation=pair.evaluation(word, meter))

    if dot(pair.initial, pair.final, meter):
        return witness([])
    basis = ForwardBasis(meter)
    nonzero, start = basis.insert(pair.initial)
    rows = [([], pair.initial)] if nonzero else []
    moves = {a: [] for a in pair.alphabet}
    # Appending to this list implements FIFO. New words always follow their whole preceding layer.
    for prefix, row in rows:
        for symbol in pair.alphabet:
            image = pair.step(row, symbol, meter)
            if dot(image, pair.final, meter):
                return witness(prefix + [symbol])
            new, coordinates = basis.insert(image)
            moves[symbol].append(coordinates)
            if new:
                rows.append((prefix + [symbol], image))
    def padded(coords):
        return strings(coords + [ZERO] * (len(rows) - len(coords)))

    return dict(header, status="equivalent",
                basis=[{"prefix": w, "row": strings(v)} for w, v in rows],
                initial_coordinates=padded(start),
                closure={a: [padded(c) for c in images] for a, images in moves.items()})
