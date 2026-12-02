"""Render single-item citations in one document with Pandoc's Haskell citeproc."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unicodedata

ROOT = Path(__file__).resolve().parents[1]


def reference(library, selected, style):
    by_id = {str(row["id"]): row for row in library}
    records = [copy.deepcopy(by_id[str(key)]) for key in selected]
    # CSL has no portable Unicode-code-point sort. Prepare an ephemeral numeric
    # sort column independently of lens.py; the style uses this column only for sorting.
    def bibliography_key(row):
        title = " ".join(row.get("title", "").split())
        return unicodedata.normalize("NFKC", title).casefold(), str(row["id"])

    for rank, row in enumerate(sorted(records, key=bibliography_key), 1):
        row["call-number"] = f"lens{rank:09d}"
    # Synthetic alphanumeric IDs keep Markdown escaping out of the comparison.
    cites = []
    for i, row in enumerate(records):
        row["id"] = f"ref{i}"
        cites.append(f"[@ref{i}]")
    manuscript = "---\nsuppress-bibliography: true\n---\n\n" + "\n\n".join(cites) + "\n"
    with tempfile.TemporaryDirectory() as d:
        source = Path(d, "references.json")
        source.write_text(json.dumps(records), encoding="utf-8")
        result = subprocess.run(["pandoc", "--citeproc", "--csl", str(ROOT / "styles" / f"{style}.csl"),
                                 "--bibliography", str(source), "-f", "markdown", "-t", "plain", "--wrap=none"],
                                input=manuscript, text=True, capture_output=True, check=True)
    if result.stderr:
        raise RuntimeError(result.stderr)
    labels = result.stdout.strip().split("\n\n")
    if len(labels) != len(selected):
        raise ValueError("unexpected citeproc paragraph count")
    return dict(zip(map(str, selected), labels))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("selection", type=Path)
    parser.add_argument("--style", choices=("editor", "suffix"), default="editor")
    args = parser.parse_args()
    labels = reference(json.loads(args.library.read_text()), json.loads(args.selection.read_text()), args.style)
    for key, label in labels.items():
        print(key, label, sep="\t")
