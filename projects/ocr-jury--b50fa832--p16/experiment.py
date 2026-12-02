"""Execute the predeclared test matrix; keep every per-document baseline and failure."""
import argparse
import json
from itertools import combinations
from channel import fit, score
from storage import read_rows

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('data', nargs='?', default='corpus/transcripts.tsv')
    a = p.parse_args()
    sources = ['gray','binary','unsharp']
    rows = read_rows(a.data,sources,labeled=True)
    reports = []
    for subset in [sources,*combinations(sources,2)]:
        model = fit(rows,list(subset))
        reports.append(score(model,rows))
    print(json.dumps(reports,indent=2,ensure_ascii=False))
