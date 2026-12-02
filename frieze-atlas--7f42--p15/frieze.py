"""Exact, anchored Conway–Coxeter friezes for labelled convex polygons."""

from itertools import combinations


class Invalid(ValueError):
    def __init__(self, code, message, **location):
        super().__init__(message)
        self.details = dict(error=code, message=message, **location)


def labels(value):
    if not isinstance(value, list) or not 3 <= len(value) <= 256:
        raise Invalid("vertices", "Supply 3 to 256 vertex labels in cyclic order.")
    if any(type(v) is not str or not 1 <= len(v) <= 48 or not v.isprintable() for v in value):
        raise Invalid("label", "Use nonempty printable string labels, up to 48 characters.")
    if len(set(value)) != len(value):
        raise Invalid("label", "Each vertex needs a unique label.")
    return value


def vector(values, n, field, minimum=1):
    if not isinstance(values, list) or len(values) != n:
        raise Invalid("length", f"{field} needs {n} entries.")
    for i, item in enumerate(values):
        if type(item) is not int or item < minimum:
            raise Invalid("integer", f"{field} needs integers of at least {minimum}.", index=i)
    return values


def edge_indices(vertices, pairs):
    n = len(vertices)
    index = {v: i for i, v in enumerate(vertices)}
    if not isinstance(pairs, list):
        raise Invalid("diagonals", "Supply a list of labelled vertex pairs.")
    edges = set()
    for i, pair in enumerate(pairs):
        if (not isinstance(pair, list) or len(pair) != 2
                or any(type(v) is not str or v not in index for v in pair)):
            raise Invalid("endpoint", "Unknown or malformed diagonal endpoints.", index=i, pair=pair)
        a, b = sorted(index[v] for v in pair)
        if a == b or b-a in (1, n-1):
            raise Invalid("boundary", "An interior diagonal must join distinct non-neighbours.", pair=pair)
        if (a, b) in edges:
            raise Invalid("duplicate", "Diagonal occurs twice.", pair=pair)
        edges.add((a, b))
    for (a, b), (c, d) in combinations(sorted(edges), 2):
        if a < c < b < d or c < a < d < b:
            raise Invalid("crossing", "Diagonals cross inside the polygon.",
                          pairs=[[vertices[a], vertices[b]], [vertices[c], vertices[d]]])
    if len(edges) != n-3:
        raise Invalid("count", f"A {n}-gon requires {n-3} diagonals.", actual=len(edges))
    return sorted(edges)


def degrees(vertices, edges):
    counts = [1] * len(vertices)
    for a, b in edges:
        counts[a] += 1
        counts[b] += 1
    return counts


def peel(vertices, q):
    """Remove the first current ear in the original cyclic listing."""
    ring = list(vertices)
    count = dict(zip(vertices, q))
    ears = []
    while len(ring) > 3:
        i = next((i for i, v in enumerate(ring) if count[v] == 1), None)
        if i is None:
            raise Invalid("missing_ear", "Remaining polygon has no vertex of degree one.",
                          step=len(ears)+1, vertices=ring, degrees=[count[v] for v in ring])
        left, tip, right = ring[i-1], ring[i], ring[(i+1) % len(ring)]
        for neighbour in (left, right):
            if count[neighbour] < 2:
                raise Invalid("adjacent_ears", "Removing this ear would leave degree zero.",
                              step=len(ears)+1, ear=tip, neighbour=neighbour)
        ears.append([left, tip, right])
        count[left] -= 1
        count[right] -= 1
        ring.pop(i)
    if any(count[v] != 1 for v in ring):
        raise Invalid("base", "Remaining triangle must have degree one at each vertex.",
                      vertices=ring, degrees=[count[v] for v in ring])
    return {"ears": ears, "base": ring}


def build_rows(q):
    """row[d][i] is the chord from vertex i-1 to i-1+d (cyclic indices)."""
    n = len(q)
    rows = [[0]*n, [1]*n, q[:]]
    for d in range(2, n):
        new = []
        for i in range(n):
            j = (i+1) % n
            numerator = rows[d][i] * rows[d][j] - 1
            divisor = rows[d-1][j]
            if divisor <= 0:
                raise Invalid("divisor", "Diamond has a nonpositive top.", row=d, index=i)
            result, remainder = divmod(numerator, divisor)
            if remainder:
                raise Invalid("division", "Diamond requires a nonintegral entry.",
                              row=d+1, index=i, numerator=numerator, divisor=divisor)
            new.append(result)
        rows.append(new)
    return rows


def check_rows(vertices, value):
    n = len(vertices)
    if not isinstance(value, list) or len(value) != n+1:
        raise Invalid("height", f"A full period needs {n+1} rows, including both zero borders.")
    for d, row in enumerate(value):
        vector(row, n, f"row {d}", 0 if d in (0, n) else 1)
        border = 0 if d in (0, n) else 1 if d in (1, n-1) else None
        if border is not None:
            for i, entry in enumerate(row):
                if entry != border:
                    raise Invalid("border", f"Expected border value {border}.", row=d, index=i,
                                  vertex=vertices[i], actual=entry)
    for d in range(1, n):
        for i in range(n):
            j = (i+1) % n
            left, right = value[d][i], value[d][j]
            top, bottom = value[d-1][j], value[d+1][i]
            if left * right - top * bottom != 1:
                raise Invalid("diamond", "Diamond determinant differs from one.", row=d, index=i,
                              vertex=vertices[i], left=left, right=right, top=top, bottom=bottom,
                              determinant=left*right-top*bottom)


def replay(vertices, proof):
    """Reinsert ears on oriented boundary edges independently of the peeling policy."""
    if not isinstance(proof, dict) or set(proof) != {"base", "ears"}:
        raise Invalid("certificate", "A certificate needs a base triangle and ordered ears.")
    def triple(value):
        return (isinstance(value, list) and len(value) == 3
                and all(type(v) is str and v in vertices for v in value) and len(set(value)) == 3)
    if not triple(proof["base"]):
        raise Invalid("certificate_base", "Base requires three distinct original labels.")
    ears = proof["ears"]
    if not isinstance(ears, list) or len(ears) != len(vertices)-3:
        raise Invalid("certificate_length", "Expected one ear for every interior diagonal.")
    ring = proof["base"].copy()
    counts = {v: 1 for v in ring}
    indexes = {v: i for i, v in enumerate(vertices)}
    edges = []
    for pos in range(len(ears)-1, -1, -1):
        if not triple(ears[pos]):
            raise Invalid("certificate_step", "Malformed labelled ear.", step=pos+1)
        a, tip, b = ears[pos]
        if a not in counts or tip in counts or ring[(ring.index(a)+1) % len(ring)] != b:
            raise Invalid("certificate_step", "Attach a new tip to an oriented boundary edge.",
                          step=pos+1, ear=ears[pos], remaining=ring)
        ring.insert(ring.index(a)+1, tip)
        counts[a] += 1
        counts[b] += 1
        counts[tip] = 1
        edges.append(tuple(sorted((indexes[a], indexes[b]))))
    start = ring.index(vertices[0])
    if ring[start:] + ring[:start] != vertices:
        raise Invalid("certificate_order", "Reconstructed cyclic order differs from input.")
    return [counts[v] for v in vertices], sorted(edges)


FORMAT = "frieze-atlas/1"
FIELDS = {"format", "vertices", "diagonals", "quiddity", "rows", "certificate"}


def verify(doc):
    if not isinstance(doc, dict) or set(doc) != FIELDS or doc.get("format") != FORMAT:
        raise Invalid("schema", "Expected a complete frieze-atlas/1 certificate bundle.")
    vertices = labels(doc["vertices"])
    edges = edge_indices(vertices, doc["diagonals"])
    q = vector(doc["quiddity"], len(vertices), "quiddity")
    reconstructed, reconstructed_edges = replay(vertices, doc["certificate"])
    if edges != reconstructed_edges:
        raise Invalid("certificate_diagonals", "Ear attachment reconstructs different diagonals.")
    if reconstructed != q or degrees(vertices, edges) != q:
        raise Invalid("certificate_degrees", "Triangle incidences differ from the supplied quiddity.")
    check_rows(vertices, doc["rows"])
    if doc["rows"][2] != q:
        raise Invalid("quiddity_row", "Row 2 differs from the stored vertex degrees.")
    return doc


def solve(doc):
    if isinstance(doc, dict) and "format" in doc:
        return verify(doc)
    if not isinstance(doc, dict) or "vertices" not in doc or len(doc) != 2:
        raise Invalid("schema", "Provide vertices and exactly one of diagonals, quiddity, rows.")
    vertices = labels(doc["vertices"])
    if "diagonals" in doc:
        q = degrees(vertices, edge_indices(vertices, doc["diagonals"]))
    elif "quiddity" in doc:
        q = vector(doc["quiddity"], len(vertices), "quiddity")
    elif "rows" in doc:
        check_rows(vertices, doc["rows"])
        q = doc["rows"][2]
    else:
        raise Invalid("schema", "Unknown representation. Use diagonals, quiddity or rows.")
    certificate = peel(vertices, q)
    _, edges = replay(vertices, certificate)
    rows = build_rows(q)
    return verify(dict(format=FORMAT, vertices=vertices,
                       diagonals=[[vertices[a], vertices[b]] for a, b in edges],
                       quiddity=q, rows=rows, certificate=certificate))
