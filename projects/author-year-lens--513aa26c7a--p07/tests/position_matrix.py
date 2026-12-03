"""Render controlled particle pairs both before and after et-al disambiguation."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lens
from oracle import reference


def personal(given, family="Meer", retained=None, dropped=None):
    name = {"family": family, "given": given}
    if retained is not None:
        name["non-dropping-particle"] = retained
    if dropped is not None:
        name["dropping-particle"] = dropped
    return name


def coauthors(name):
    wu, singh, lang = personal("Li", "Wu"), personal("Raj", "Singh"), personal("Kit", "Lang")
    return {"first": [name, singh, lang], "visible-second": [wu, name],
            "new-second": [wu, name, singh], "new-third": [wu, singh, name, lang]}


def cases():
    plain = personal("Jane")
    return [
        ("same-retained", personal("Jane", retained="van"), personal("Jan", retained="van")),
        ("different-retained", personal("Jane", retained="de"), personal("Jan", retained="van")),
        ("one-retained", plain, personal("Jan", retained="van")),
        ("same-given", plain, personal("Jane", retained="van")),
        ("different-initials", plain, personal("Lia", retained="van")),
        ("different-family", plain, personal("Jan", "Mar", retained="van")),
        ("same-dropped", personal("Jane", dropped="de"), personal("Jan", dropped="de")),
        ("different-dropped", personal("Jane", dropped="de"), personal("Jan", dropped="van")),
        ("different-particle-fields", personal("Jane", dropped="de"), personal("Jan", retained="van")),
        ("raw-spelling", plain, personal("Jan", "van Meer")),
        ("structured-vs-raw", personal("Jane", "van Meer"), personal("Jan", retained="van")),
        ("capitalized-compound", plain, personal("Jan", "Van Meer")),
        ("explicit-empty", plain, personal("Jan", "van Meer", retained="")),
        ("elided-particle", plain, personal("Jan", "d’Meer")),
        ("hyphenated-particle", plain, personal("Jan", "al-Meer")),
        ("literal", {"literal": "Meer"}, personal("Jan", retained="van")),
        ("missing-given", personal(""), personal("", retained="van")),
        ("identical-authors", plain, plain),
    ]


def position_matrix():
    books = []
    descriptors = {}
    for i, (scenario, left, right) in enumerate(cases()):
        for j, (position, authors) in enumerate(coauthors(left).items()):
            # One year per pair prevents cross-case collisions in the same document.
            for side, names in enumerate((authors, coauthors(right)[position])):
                key = f"pos{i:02}-{j}-{side}"
                books.append(dict(id=key, title=key, type="book", author=names,
                                  issued={"date-parts": [[2000 + i * 4 + j]]}))
                descriptors[key] = (scenario, position)
    ids = [b["id"] for b in books]
    for style in ("editor", "suffix"):
        expected = reference(books, ids, style)
        for row in lens.analyze(books, ids, style)["rows"]:
            key = row["id"]
            yield (*descriptors[key], style, key, row["final"], expected[key])


if __name__ == "__main__":
    print("case", "position", "style", "id", "lens", "citeproc", sep="\t")
    errors = 0
    for row in position_matrix():
        print(*row, sep="\t")
        errors += row[-2] != row[-1]
    sys.exit(1 if errors else 0)
