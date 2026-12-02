"""Measure recalculation counts under edits to the same 1,202-cell sheet."""
import json
from sheet import Workbook


def measure(count=400):
    # A1 gates 400 independent choices. B/C are row quotes, D is the selected quote.
    cells = {"A1":0, "Z1":"=D1+D2"}
    for row in range(1, count+1):
        cells[f"B{row}"] = row
        cells[f"C{row}"] = -row
        cells[f"D{row}"] = f"=IF(A1,C{row},B{row})"
    book = Workbook(cells)
    rows = []
    for label, changes, expected in [
        ("inactive quote, linked row", {"C1":5}, 1),
        ("active quote, linked row", {"B1":5}, 3),
        ("switch every row", {"A1":1}, count+2),
        ("inactive quote after switch", {"B1":7}, 1),
        ("active quote, unlinked row", {"C3":9}, 2),
        ("repeat same edit", {"C3":9}, 0),
    ]:
        trace = book.edit(changes)
        actual = len(trace["evaluated"])
        assert actual == expected, (label, actual, expected)
        rows.append({"case":label, "edit":changes, "incremental":actual,
                     "full_roots":len(cells), "edges_added":len(trace["added"]),
                     "edges_removed":len(trace["removed"])})
    return rows


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
