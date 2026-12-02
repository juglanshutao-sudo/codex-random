"""V0: assess gap-handling and compression by exact alignment on training pages."""
import csv
from collections import Counter
from pathlib import Path
from alignment import columns, distance

if __name__ == "__main__":
    rows = list(csv.DictReader(Path("corpus/transcripts.tsv").open(), delimiter="\t"))
    totals = Counter()
    for row in rows:
        if row["split"] != "train":
            continue
        sources = [row[k] for k in ("gray", "binary", "unsharp")]
        aligned = list(columns(sources))
        assert ["".join(col[i] for col in aligned) for i in range(3)] == sources
        totals["lines"] += 1
        totals["aligned_columns"] += len(aligned)
        totals["disagreements"] += sum(len(set(col)) > 1 for col in aligned)
        totals["gap_disagreements"] += sum("" in col for col in aligned)
        vote = "".join(Counter(col).most_common(1)[0][0] for col in aligned)
        totals["voting_edits"] += distance(vote, row["truth"])
        totals["gray_edits"] += distance(sources[0], row["truth"])
    print(dict(totals))
