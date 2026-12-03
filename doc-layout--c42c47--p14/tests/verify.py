"""Re-run from any directory, prints reproducible raw measurements as JSON."""
import ast
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from oracle import enumerate_layouts, select

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from layout import parse, render


def call(*args, data=None):
    return subprocess.run([sys.executable, str(root / "doclayout.py"), *map(str, args)],
                          input=data, capture_output=True)


def sample(name):
    return json.loads((root / "examples" / (name + ".json")).read_text())


def tagged(node, path="#"):
    node.setdefault("id", path)
    for i, c in enumerate(node.get("items", [])):
        tagged(c, f"{path}/items/{i}")
    if "doc" in node:
        tagged(node["doc"], path + "/doc")
    return node


def leaf(s):
    if s in ("line", "hardline", "softline"):
        return {"op": s}
    return {"op": "text", "s": s}


def cat(*x):
    return dict(op="concat", items=list(x))


def group(x):
    return dict(op="group", doc=x)


def nest(x, n):
    return dict(op="nest", by=n, doc=x)


def gen(rng, depth):
    if depth == 0 or rng.random() < .33:
        return leaf(rng.choice(["", "a", "bb", "longword", "line", "softline", "hardline"]))
    choice = rng.randrange(3)
    if choice == 0:
        return group(gen(rng, depth - 1))
    if choice == 1:
        return nest(gen(rng, depth - 1), rng.randrange(5))
    return cat(*(gen(rng, depth - 1) for _ in range(rng.randint(0, 3))))


def fields(result):
    return [(g["source"], g["mode"] == "flat", g["inherited"], g["line"], g["column"])
            for g in result["groups"]]


def main():
    rng = random.Random(1741)
    small = []
    # Exhaust a two-sibling grammar; vary the text, possible breaks and both outer suffixes.
    for a in ("", "a", "abc"):
        for b in ("b", "yz"):
            for x in ("line", "hardline", "softline"):
                for y in ("line", "hardline", "softline"):
                    for tail in ("", ")!"):
                        small.append(cat(group(cat(leaf(a), leaf(x), leaf(b))),
                                         group(nest(cat(leaf(b), leaf(y), leaf(a)), 2)), leaf(tail)))
    corpus = small + [group(gen(rng, 5)) for _ in range(400)]
    checked = count = 0
    dig = hashlib.sha256()
    for raw in corpus:
        tagged(raw)
        variants = enumerate_layouts(raw)
        count += len(variants)
        doc = parse(raw)
        for w in range(1, 13):
            text, events = select(variants, w)
            actual = render(doc, w)
            assert actual["text"].encode() == text.encode() and fields(actual) == events, (raw,w)
            dig.update(json.dumps([w, text, events]).encode())
            checked += 1
    examples = {}
    for name in ("closing-suffix", "report-call", "nested-list"):
        raw = sample(name)
        variants = enumerate_layouts(tagged(raw))
        cmd = call(root / "examples" / (name + ".json"), "-w", "1..60", "-f", "json")
        cmd.check_returncode()
        with tempfile.TemporaryDirectory(prefix="doc-layout-p14-") as temp:
            export = Path(temp) / "report.json"
            export.write_bytes(cmd.stdout)
            result = json.loads(export.read_bytes())
        previous, reference_changes = {}, []
        for w, row in enumerate(result["results"], 1):
            text, events = select(variants, w)
            assert row["width"] == w and row["text"].encode() == text.encode() and fields(row) == events
            for name_id, flat, inherited, _, _ in events:
                mode = ("flat" if flat else "break") + ("*" if inherited else "")
                if mode != previous.get(name_id):
                    reference_changes.append((w, name_id, previous.get(name_id), mode))
                previous[name_id] = mode
        assert reference_changes == [(c["width"], c["source"], c["before"], c["after"]) for c in result["changes"]]
        examples[name] = reference_changes

    # Demonstrate the real program fragment exists as executable Python, compare its AST.
    code = (root / "doclayout.py").read_text()
    template = ast.parse('print(json.dumps(report, indent=2, ensure_ascii=True))', mode="eval").body
    assert any(ast.dump(node) == ast.dump(template) for node in ast.walk(ast.parse(code)))
    for w in (1, 25, 48, 49, 53, 54, 60):
        output = call(root / "examples/report-call.json", "-w", w, "-f", "text")
        output.check_returncode()
        assert ast.dump(ast.parse(output.stdout, mode="eval").body) == ast.dump(template)
    edge = {}
    cases = {
        "empty": (cat(), 1, ""),
        "inner-hardline": (group(cat(leaf("a"),leaf("hardline"),leaf("b"))), 9, "a\nb"),
        "long-atom": (group(leaf("longword")), 3, "longword"),
        "context-overflow": (cat(leaf("aa"),leaf("bb")), 3, "aabb"),
        "indent-overflow": (nest(cat(leaf("hardline"),leaf("x")), 5), 3, "\n     x"),
        "past-end": (cat(leaf("longword"),group(cat())), 3, "longword"),
        "softline-empty": (group(cat(leaf("a"),leaf("softline"),leaf("b"))), 2, "ab"),
    }
    for name, (raw,w,text) in cases.items():
        r = render(parse(raw),w)
        assert r["text"].encode() == text.encode()
        edge[name] = r
    assert edge["inner-hardline"]["groups"][0]["witness"]["reason"] == "hardline"
    assert edge["long-atom"]["overflows"][0]["first_over"] == 4
    assert edge["long-atom"]["overflows"][0]["intrinsic"]
    assert not edge["context-overflow"]["overflows"][0]["intrinsic"]
    assert edge["indent-overflow"]["overflows"][0]["kind"] == "indent"
    assert edge["past-end"]["groups"][0]["witness"]["reason"] == "already_overfull"
    for bad in (leaf("ê"), {"op":"nest","by":True,"doc":cat()},cat(dict(op="line",id="x"),dict(op="line",id="x")),{"op":"text"}):
        try:
            parse(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    blob = json.dumps(sample("closing-suffix")).encode()
    assert call("-", "-w", "6", "-f", "text", data=blob).stdout == b"(aa\nbb)"
    for args, data in [(("-", "-w","0"),blob), (("-", "-w","6,7", "-f","text"),blob),
                       (("-", "-g","absent"),blob), (("-",),b"{")]:
        response = call(*args, data=data)
        assert response.returncode == 2 and response.stderr and not response.stdout
    print(json.dumps(dict(seed=1741, exhaustive_trees=len(small), random_trees=len(corpus)-len(small),
                          legal_layouts=count, width_comparisons=checked, sha256=dig.hexdigest(),
                          reimported_widths_per_example=60, changes=examples, boundaries=edge),indent=2))


if __name__ == "__main__":
    main()
