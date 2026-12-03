"""Independent verifier. This module never invokes or imports the forward search."""
from model import Pair, COMPUTE_BITS, array, axpy, combination, dot, fields, require, vector


def reduced_basis(vectors, meter):
    """Stream a basis using pivots in column order; retain normalized echelon rows."""
    pivots = {}
    for raw in vectors:
        row = raw.copy()
        for column in sorted(pivots):
            axpy(row, -row[column], pivots[column], meter)
        pivot = next((j for j, x in enumerate(row) if x), None)
        if pivot is not None:
            scale = row[pivot]
            meter.use(len(row))
            pivots[pivot] = [meter.checked(x / scale) for x in row]
    return list(pivots.values())


def replay(pair, prefix, meter):
    row = pair.initial
    for symbol in prefix:
        row = pair.step(row, symbol, meter)
    return row


def check_closure(pair, proof, meter):
    basis = proof["basis"]
    require(type(basis) is list and len(basis) <= pair.width, "invalid basis size")
    rows = []
    for entry in basis:
        fields(entry, ("prefix", "row"), "basis entry")
        prefix = pair.word(entry["prefix"], pair.width - 1)
        row = vector(entry["row"], pair.width, "basis row", COMPUTE_BITS)
        require(row == replay(pair, prefix, meter), "prefix does not produce claimed basis row")
        require(dot(row, pair.final, meter) == 0, "basis row has nonzero terminal projection")
        rows.append(row)
    require(len(reduced_basis(rows, meter)) == len(rows), "dependent certificate rows")

    def reconstruct(raw):
        coords = vector(raw, len(rows), "basis coordinates", COMPUTE_BITS)
        return combination(coords, rows, pair.width, meter)

    require(reconstruct(proof["initial_coordinates"]) == pair.initial, "initial coordinates mismatch")
    closure = proof["closure"]
    fields(closure, pair.alphabet, "closure")
    for symbol in pair.alphabet:
        coords = array(closure[symbol], len(rows), "closure images")
        for row, image in zip(rows, coords):
            require(reconstruct(image) == pair.step(row, symbol, meter),
                    f"closure mismatch for {symbol!r}")


def check_witness(pair, proof, meter):
    word = pair.word(proof["word"], pair.width - 1)
    actual = pair.evaluation(word, meter)
    require(actual["difference"] != "0", "word fails to distinguish models")
    require(proof["evaluation"] == actual, "witness evaluation or trace mismatch")
    if not word:
        return

    # Every nonzero complete path lies in the reachable and co-reachable subgraph.
    # Keep the original dimensions in the public trace already checked above.
    from trim import projection
    _, compact = projection(pair, meter)
    pair = Pair(compact)

    # columns[k] spans all M(suffix) * final for suffixes of *exactly* length k.
    columns = [[pair.final]]
    for length in range(len(word)):
        layer = columns[length]
        require(all(dot(pair.initial, col, meter) == 0 for col in layer),
                "a shorter distinguishing word exists")
        if length + 1 < len(word):
            images = (pair.prepend(col, a, meter) for a in pair.alphabet for col in layer)
            columns.append(reduced_basis(images, meter))

    row = pair.initial
    for index, token in enumerate(word):
        suffix_basis = columns[len(word) - index - 1]
        for earlier in pair.alphabet[:pair.alphabet.index(token)]:
            alternate = pair.step(row, earlier, meter)
            require(all(dot(alternate, col, meter) == 0 for col in suffix_basis),
                    "an earlier distinguishing word of the same length exists")
        row = pair.step(row, token, meter)


def verify(pair, proof, meter):
    require(type(proof) is dict, "proof must be an object")
    status = proof.get("status")
    require(status in ("equivalent", "different"), "unknown proof status")
    common = ("format", "model_sha256", "status")
    extra = ("basis", "initial_coordinates", "closure") if status == "equivalent" else ("word", "evaluation")
    fields(proof, common + extra, "proof")
    require(proof["format"] == "rww/1", "unknown proof format")
    require(proof["model_sha256"] == pair.digest, "proof belongs to another model")
    if status == "equivalent":
        check_closure(pair, proof, meter)
    else:
        check_witness(pair, proof, meter)
    return {"status": "verified", "claim": status, "model_sha256": pair.digest}


def verify_trim(source, package, meter):
    """Check both support partitions and every retained coefficient against the source."""
    fields(package, ("format", "source_sha256", "projected_sha256", "states", "model"), "trim package")
    require(package["format"] == "rww-trim/1" and package["source_sha256"] == source.digest,
            "trim package belongs to another model or format")
    compact = Pair(package["model"])
    require(compact.digest == package["projected_sha256"], "projected model digest mismatch")
    require(compact.alphabet == source.alphabet, "projected alphabet mismatch")
    fields(package["states"], ("left", "right"), "trim state maps")
    for side in ("left", "right"):
        original = getattr(source, side)
        result = getattr(compact, side)
        indices = range(len(original.initial))
        # Independent fixed-point saturation of the labeled support. No call to the trimmer.
        edges = set()
        for matrix in original.transitions.values():
            for i, row in enumerate(matrix):
                meter.use(len(row))
                edges.update((i, j) for j, value in enumerate(row) if value)
        forward = {i for i in indices if original.initial[i]}
        backward = {i for i in indices if original.final[i]}
        while True:
            meter.use(2 * len(edges) + 1)
            next_forward = forward | {j for i, j in edges if i in forward}
            next_backward = backward | {i for i, j in edges if j in backward}
            if next_forward == forward and next_backward == backward:
                break
            forward, backward = next_forward, next_backward
        kept = sorted(forward & backward)
        expected = dict(kept=kept, unreachable=sorted(set(indices) - forward),
                        reachable_without_final=sorted(forward - backward))
        state_map = package["states"][side]
        fields(state_map, expected, f"{side} support")
        for key, wanted in expected.items():
            received = array(state_map[key], len(wanted), key)
            require(all(type(i) is int for i in received) and received == wanted, f"{side} {key} mismatch")
        if not kept:
            require(result.initial == result.final == [0] and all(m == [[0]] for m in result.transitions.values()),
                    f"{side} empty support requires the canonical zero state")
            continue
        require(result.initial == [original.initial[i] for i in kept] and
                result.final == [original.final[i] for i in kept], f"{side} projected boundary mismatch")
        for token, matrix in result.transitions.items():
            meter.use(len(kept) ** 2)
            require(matrix == [[original.transitions[token][i][j] for j in kept] for i in kept],
                    f"{side} projected transition mismatch for {token!r}")
    return {"status": "verified", "claim": "structural_projection", "source_sha256": source.digest,
            "projected_sha256": compact.digest}
