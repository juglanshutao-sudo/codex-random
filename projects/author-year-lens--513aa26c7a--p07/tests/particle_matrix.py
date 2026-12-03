"""Independent citeproc comparison over all unordered pairs of 16 source names."""
import itertools
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lens
from oracle import reference


def make_name(given="", non_dropping="", dropping=""):
    name = {"family": "Meer"}
    for key, value in (("given", given), ("non-dropping-particle", non_dropping),
                       ("dropping-particle", dropping)):
        if value:
            name[key] = value
    return name


def matrix():
    names = [make_name(), make_name("Jan"), make_name("Julia"), make_name("Ana"),
             make_name("J"), make_name("J."), make_name("Jan", dropping="van"),
             make_name("Julia", dropping="van"), make_name("Jan", dropping="de"),
             make_name(dropping="de"), make_name("Jan", "van der"), make_name("Julia", "van der"),
             make_name("Jan", "d'"), make_name("Jan", "d’"), {"family": "van der Meer", "given": "Jan"},
             {"literal": "Meer"}]
    books = []
    # A different year for each pair isolates its collisions inside one real
    # manuscript while preserving the same citeproc process and style settings.
    for pair, authors in enumerate(itertools.combinations_with_replacement(names, 2)):
        for position, author in enumerate(authors):
            key = f"case{pair:03}-{position}"
            books.append(dict(id=key, type="book", title=key, author=[author],
                              issued={"date-parts": [[2000 + pair]]}))
    selection = [row["id"] for row in books]
    for style in ("editor", "suffix"):
        report = lens.analyze(books, selection, style)
        expected = reference(books, selection, style)
        for row in report["rows"]:
            yield style, row["id"], row["final"], expected[row["id"]]


if __name__ == "__main__":
    print("style", "id", "lens", "citeproc", sep="\t")
    differences = 0
    for style, key, label, reference_label in matrix():
        print(style, key, label, reference_label, sep="\t")
        differences += label != reference_label
    sys.exit(1 if differences else 0)
