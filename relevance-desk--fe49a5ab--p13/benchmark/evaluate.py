"""Five disjoint title folds. Fit IDF and choose twenty examples on the training pool."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import feedback, fingerprint, fit, rank, title_key, vector

QUERY = "systematic literature reviews in software engineering"


def read_rows(path):
    titles, judgments = {}, {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["key"]
            if key in titles or key != fingerprint(title_key(row["title"])) or row["included"] not in ("0", "1"):
                raise ValueError("invalid title key, duplicate or judgment")
            titles[key] = row["title"]
            judgments[key] = int(row["included"])
    return titles, judgments


def train_and_score(train, test, reveal):
    if set(train) & set(test):
        raise ValueError("training and test titles overlap")
    idf = fit(train.values())
    trainvec = {d: vector(t, idf) for d, t in train.items()}
    testvec = {d: vector(t, idf) for d, t in test.items()}
    ties = {d: d for d in (*train, *test)}
    query = vector(QUERY, idf)
    inspected = [d for d, _ in rank(trainvec, query, ties)[:20]]
    labels = {d: ("relevant" if reveal(d) else "nonrelevant") for d in inspected}
    tuned = feedback(query, trainvec, labels)
    return rank(testvec, query, ties), rank(testvec, tuned, ties), labels


def metrics(ranking, labels):
    relevant = sum(labels[d] for d, _ in ranking)
    if relevant == 0:
        raise ValueError("fold has no relevant titles")
    found, precision_sum, at20 = 0, 0., 0
    for position, (doc, _) in enumerate(ranking, 1):
        if labels[doc]:
            found += 1
            precision_sum += found / position
            at20 += int(position <= 20)
    return precision_sum / relevant, at20 / relevant


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path(__file__).with_name("kitchenham-titles.csv"))
    parser.add_argument("--pairs", type=Path, help="write per-title paired ranks and scores")
    args = parser.parse_args()
    titles, judgments = read_rows(args.data)
    paired = []
    summaries = []
    print("fold,train,test,feedback,feedback_positive,test_positive,AP_initial,AP_feedback,R20_initial,R20_feedback")
    for fold in range(5):
        train = {d: t for d, t in titles.items() if int(d, 16) % 5 != fold}
        test = {d: t for d, t in titles.items() if d not in train}
        base, tuned, labels = train_and_score(train, test, judgments.__getitem__)
        a, r = metrics(base, judgments)
        b, s = metrics(tuned, judgments)
        summaries.append((a,b,r,s))
        print(f"{fold},{len(train)},{len(test)},{len(labels)},{list(labels.values()).count('relevant')},"
              f"{sum(judgments[d] for d in test)},{a:.6f},{b:.6f},{r:.6f},{s:.6f}")
        before = {d: (i, score) for i, (d, score) in enumerate(base, 1)}
        for final, (d, score) in enumerate(tuned, 1):
            first, initial_score = before[d]
            paired.append((fold,d,judgments[d],first,final,f"{initial_score:.10f}",f"{score:.10f}"))
    averages = [sum(values) / len(values) for values in zip(*summaries)]
    print("macro,,,,,," + ",".join(f"{v:.6f}" for v in averages))
    if args.pairs:
        with args.pairs.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("fold","key","included","initial_rank","feedback_rank","initial_score","feedback_score"))
            writer.writerows(paired)


if __name__ == "__main__":
    main()
