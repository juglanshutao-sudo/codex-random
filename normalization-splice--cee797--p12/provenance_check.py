"""Check every differing single seam in all five official columns against an inversion oracle."""
from collections import Counter
import gzip
import json

from nfc import DATA, StreamNFC, label, normalize, tables
from splice import inspect


def parse(fields):
    return ["".join(chr(int(x, 16)) for x in field.split()) for field in fields]


def check(chunks, expected, naive_pieces, counts):
    report = inspect(chunks)
    naive = "".join(naive_pieces)
    index = next((i for i in range(min(len(expected), len(naive))) if expected[i] != naive[i]),
                 min(len(expected), len(naive)))
    diff = report["first_difference"]
    if diff["index"] != index or report["nfc"] != expected or report["naive"] != naive:
        raise AssertionError((chunks, index, diff))
    coords = [(k,j) for k, s in enumerate(chunks) for j in range(len(s))]
    def offsets(positions):
        for pos in positions:
            if (pos["chunk"], pos["in_chunk"]) != coords[pos["offset"]]:
                raise AssertionError(("coordinate", chunks, pos))
        return [p["offset"] for p in positions]
    focus = set(offsets(diff["input_positions"]))
    baseline = offsets(diff["naive_input_positions"])
    if index < len(naive):
        block = next(k for k in range(len(chunks)) if index < sum(map(len, naive_pieces[:k+1])))
        local = StreamNFC(trace=True)
        local.feed(chunks[block])
        local.finish()
        u = local.output_units[index - sum(map(len, naive_pieces[:block]))]
        anchor = sum(map(len, chunks[:block]))
        if baseline != sorted(anchor + k for k in u.source) or label(u.cp) != diff["naive"]:
            raise AssertionError(("baseline provenance", chunks))
    elif baseline:
        raise AssertionError(("unexpected baseline", chunks))

    actual = {w["event"]: w for w in diff["witnesses"]}
    required = set()
    for seq, e in enumerate(report["events"]):
        if e["kind"] == "compose":
            crossings = {(a,b) for a in e["left"]["source"] for b in e["right"]["source"]
                         if coords[a][0] != coords[b][0]}
            if not crossings or not focus.intersection(e["result"]["source"]):
                continue
            required.add(seq)
            w = actual[seq]
            if tuple(offsets([w["left"], w["right"]])) not in crossings:
                raise AssertionError(("false composition witness", chunks, w))
        elif e["kind"] == "reorder":
            units = e["before"]
            classes = [tables().ccc[int(u["cp"][2:],16)] for u in units]
            order = sorted(range(len(units)), key=classes.__getitem__)
            rank = {original: position for position, original in enumerate(order)}
            if e["after"] != [units[i] for i in order]:
                raise AssertionError(("unstable ordering", chunks))
            # Exhaustively enumerate ACTUAL crossings by the changed rank of unit identities.
            inversions = set()
            for i, a in enumerate(units):
                for j in range(i+1, len(units)):
                    x,y = a["source"][0], units[j]["source"][0]
                    if rank[i] > rank[j] and coords[x][0] != coords[y][0] and focus & {x,y}:
                        inversions.add((i,j))
            if not inversions:
                continue
            required.add(seq)
            w = actual[seq]
            i,j = w["before_indexes"]
            if (i,j) not in inversions or w["ccc"] != [classes[i], classes[j]]:
                raise AssertionError(("false inversion witness", chunks, w))
            if offsets([w["left"], w["right"]]) != [units[i]["source"][0],units[j]["source"][0]]:
                raise AssertionError(("wrong inversion source", chunks, w))
        else:
            continue
        counts[e["kind"] + "_witnesses"] += 1
    if not required or required != set(actual) or diff["cross_chunk_events"] != sorted(required):
        raise AssertionError(("seam attribution", chunks, required, actual))
    counts["differing_seams"] += 1


def main():
    counts = Counter()
    with gzip.open(DATA/"NormalizationTest.txt.gz", "rt", encoding="utf8") as stream:
        for raw in stream:
            data = raw.partition("#")[0].strip()
            if not data or data.startswith("@"):
                continue
            cols = parse(data.split(";")[:5])
            for i, s in enumerate(cols):
                expected = cols[1 if i < 3 else 3]
                for cut in range(len(s)+1):
                    chunks = (s[:cut], s[cut:])
                    naive = list(map(normalize, chunks))
                    counts["official_seams"] += 1
                    if "".join(naive) != expected:
                        check(chunks, expected, naive, counts)
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
