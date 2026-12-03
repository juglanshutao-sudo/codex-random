"""Independent verifier. This module never invokes or imports the forward search."""
from model import COMPUTE_BITS, array, axpy, combination, dot, fields, require, vector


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
