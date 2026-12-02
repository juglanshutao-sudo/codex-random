"""Create a reopenable real screening session using the training pool of fold zero."""
import argparse
import csv
from contextlib import closing
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmark.evaluate import QUERY, read_rows
from desk import Corpus, compare, create_session, display_comparison, open_session, record
from model import rank


def replay(destination):
    data = Path(__file__).with_name("kitchenham-titles.csv")
    titles, labels = read_rows(data)
    training = {key: title for key, title in titles.items() if int(key, 16) % 5 != 0}
    with TemporaryDirectory() as tmp:
        corpus = Path(tmp) / "titles.csv"
        with corpus.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("id", "title", "text", "source"))
            for key, title in training.items():
                writer.writerow((key, title, "", "Kitchenham 2010 · " + key[:12]))
        create_session(destination, corpus, QUERY)
    with closing(open_session(destination)) as db:
        index = Corpus.load(db)
        initial = rank(index.vectors, index.initial, index.ties)
        decisions = {}
        for revision, (key, _) in enumerate(initial[:20], 1):
            label = "relevant" if labels[key] else "nonrelevant"
            with db:
                record(db, key, label, "published inclusion" if labels[key] else "published exclusion")
            decisions[key] = label
            if revision == 5:
                ranked_at_five = rank(index.vectors, index.query_at(decisions), index.ties)
        ranked_at_twenty = rank(index.vectors, index.query_at(decisions), index.ties)
        earlier = {key: pos for pos, (key, _) in enumerate(ranked_at_five, 1)}
        gains = [(earlier[key] - pos, key) for pos, (key, _) in enumerate(ranked_at_twenty, 1)
                 if key not in decisions]
        _, focus = max(gains)
        return compare(db, focus, 5, 20)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new SQLite session")
    display_comparison(replay(parser.parse_args().destination))
