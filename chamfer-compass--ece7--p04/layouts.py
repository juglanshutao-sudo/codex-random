"""Stress owner assignments with symmetric, collinear, clustered and scattered sites."""
import csv
import sys
from study import evaluate


def layouts():
    for n in (19, 31, 49):
        m = n // 2
        for shape, sources in {
            "square": [(2,2), (n-3,2), (2,n-3), (n-3,n-3)],
            "collinear": [(2,m), (m,m), (n-3,m)],
            "near-line": [(2,m), (m,m+1), (n-3,m-1)],
            "cluster": [(m,m), (m-1,m+1), (m+2,m), (m+1,m-2)],
            "off-axis": [(0,1), (n-4,4), (6,m+2), (m-2,n-1)],
        }.items():
            for field in evaluate(n,n,sources,shape):
                keys = ("geometry","width","mask","unique_with_competitor","certified",
                        "switches","added_ties","euclidean_ties","preserved_ties",
                        "narrowed_ties","expanded_ties","changed_ties","certified_errors")
                yield {k: field[k] for k in keys}


if __name__ == "__main__":
    rows = list(layouts())
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
