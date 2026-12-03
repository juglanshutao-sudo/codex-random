"""Cross-check grouped CLI runs with direct, unmodified CSL-JSON and style files."""
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SEED = 513075


def generate():
    rng = random.Random(SEED)
    all_books = []
    for case in range(96):
        size = 3 + case % 2
        lead = {"family": "Lee", "given": "Hong"}
        second = [{"family":"Roy", "given":g} for g in ("Jim", "John", "J.", "Ana")]
        third = [{"family":"Meer", "given":"Jan", "dropping-particle":"van"},
                 {"family":"Meer", "given":"Judy"}, {"family":"Meer", "given":"John", "non-dropping-particle":"van"},
                 {"family":"Park","given":"Mina"}, {"literal":"Meer"}]
        names = []
        for member in range(size):
            if member and case % 7 == 0 and member == size - 1:
                authors = list(names[0])  # Repeated, fully identical name sequence.
            else:
                authors = [lead, rng.choice(second), rng.choice(third)]
                if rng.random() < .5:
                    authors.append(rng.choice(third))
                if case % 9 == 0 and member == 1:
                    authors = authors[:2]
            names.append(authors)
            key = f"g{case:03}r{member}"
            all_books.append(dict(id=key, type="book", title=key, author=authors,
                                  issued={"date-parts":[[2000 + case]]}))
    rng.shuffle(all_books)
    return all_books


def command(argv, input_text=None):
    return subprocess.run(argv, input=input_text, capture_output=True, encoding="utf-8", check=True).stdout


def replay_trace(report):
    current = {r["id"]: r["initial"] for r in report["rows"]}
    for step in report["rounds"]:
        prior = {k: b["label"] for b in step["before"] for k in b["ids"]}
        after = {k: b["label"] for b in step["after"] for k in b["ids"]}
        if set(prior) != set(after) or any(current[k] != v for k, v in prior.items()):
            raise ValueError(f"broken trace at round {step['round']}")
        current.update(after)
    if current != {r["id"]: r["final"] for r in report["rows"]}:
        raise ValueError("trace does not reach actual final labels")
    return current


def compare_generated():
    books = generate()
    keys = [b["id"] for b in reversed(books)]
    with tempfile.TemporaryDirectory() as d:
        source, chosen = Path(d, "original.json"), Path(d, "cited.json")
        source.write_text(json.dumps(books), encoding="utf-8")
        chosen.write_text(json.dumps(keys), encoding="utf-8")
        manuscript = "---\nsuppress-bibliography: true\n---\n\n" + "\n\n".join(f"[@{k}]" for k in keys)
        for style in ("editor", "suffix"):
            args = [sys.executable, "-B", str(ROOT / "lens.py"), "analyze", str(source), str(chosen),
                    "--style", style, "--format", "json"]
            report = json.loads(command(args))
            observed = replay_trace(report)
            # The direct processor sees the original ID, title and complete raw
            # data. ASCII titles encode the same tie order as the declared policy.
            csl = ROOT / "styles" / (style + ".csl")
            expected = command(["pandoc", "--citeproc", "--bibliography", str(source), "--csl", str(csl),
                                "-f", "markdown", "-t", "plain", "--wrap=none"], manuscript).strip().split("\n\n")
            if len(expected) != len(keys):
                raise ValueError("direct reference omitted a citation")
            for k, label in zip(keys, expected):
                yield style, k, observed[k], label


if __name__ == "__main__":
    print("style", "id", "trace_final", "raw_citeproc", sep="\t")
    mismatches = 0
    for row in compare_generated():
        print(*row, sep="\t")
        mismatches += row[2] != row[3]
    sys.exit(1 if mismatches else 0)
