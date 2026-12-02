"""Audit the diagnostic export against the frozen files using only standard-library math."""
import csv
from datetime import datetime
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import zipfile


def validate(root, result):
    frozen = root / "evidence/original"
    model = json.loads((frozen / "model.json").read_text())
    report = json.loads((frozen / "report.json").read_text())
    summary = json.loads((result / "comparison.json").read_text())
    for key, path in [("model_sha256", frozen / "model.json"),
                      ("report_sha256", frozen / "report.json"),
                      ("archive_sha256", root / "data/occupancy.zip")]:
        assert summary[key] == hashlib.sha256(path.read_bytes()).hexdigest()

    def score(values):
        raw = model["intercept"]
        for v, mean, scale, coef in zip(values, model["mean"], model["scale"], model["coef"]):
            raw += (v-mean)/scale * coef
        return 1/(1+math.exp(-model["slope"]*raw - model["offset"]))

    paired = dict.fromkeys(("both_correct", "both_wrong", "light_only_correct", "full_only_correct"), 0)
    sensitivity = {f: [0, 0] for f in model["features"]}
    with (result / "disagreements.csv").open() as stream:
        trace = list(csv.DictReader(stream))
    with (result / "intervals.csv").open() as stream:
        spans = list(csv.DictReader(stream))
    expected_disagreements = []
    with zipfile.ZipFile(root/"data/occupancy.zip") as archive:
        source = csv.reader(io.TextIOWrapper(archive.open("datatest2.txt")))
        columns = next(source)[1:-1]
        assert columns == model["features"]
        for i, row in enumerate(source):
            date = row[1]
            x = list(map(float, row[2:-1]))
            y = int(row[-1])
            p = score(x)
            full = int(p >= .5)
            light = int(x[columns.index("Light")] >= report["light_threshold_lux"])
            if light == full:
                paired["both_correct" if full == y else "both_wrong"] += 1
            else:
                paired["full_only_correct" if full == y else "light_only_correct"] += 1
                actual = trace[len(expected_disagreements)]
                assert actual["date"] == date and int(actual["label"]) == y
                assert (int(actual["full_occupied"]), int(actual["light_occupied"])) == (full, light)
                assert [float(actual[f]) for f in columns] == x
                assert math.isclose(float(actual["full_p"]), p, abs_tol=1e-13)
                expected_disagreements.append((i, date, full, light, y))
            for j, feature in enumerate(columns):
                variant = x.copy()
                variant[j] = model["mean"][j]
                changed = score(variant)
                if int(changed >= .5) != full:
                    sensitivity[feature][int(full == y)] += 1
                if full != light:
                    assert math.isclose(float(actual[f"p_at_mean_{feature}"]), changed, abs_tol=1e-13)

    assert paired == summary["paired"] and sum(paired.values()) == summary["n"] == 9752
    assert len(expected_disagreements) == len(trace) == summary["disagreement_rows"]
    for j, (feature, (removed, added)) in enumerate(sensitivity.items()):
        assert summary["at_fit_mean"][feature] == {
            "fit_mean": model["mean"][j], "changed": removed+added,
            "errors_removed": removed, "errors_added": added}

    # Independently delimit maximal runs by adjacency, time gaps and prediction direction.
    bounds = [0]
    for j, (a, b) in enumerate(itertools.pairwise(expected_disagreements), 1):
        gap = datetime.fromisoformat(b[1]) - datetime.fromisoformat(a[1])
        if b[0] != a[0]+1 or b[2] != a[2] or gap.total_seconds() > 90:
            bounds.append(j)
    bounds.append(len(trace))
    assert len(bounds)-1 == len(spans) == summary["intervals"]
    for number, (first, stop) in enumerate(itertools.pairwise(bounds), 1):
        rows = expected_disagreements[first:stop]
        expected = {"interval": number, "start": rows[0][1], "end": rows[-1][1],
                    "full_occupied": rows[0][2], "light_occupied": rows[0][3],
                    "observations": len(rows), "full_correct": sum(r[2] == r[4] for r in rows),
                    "light_correct": sum(r[3] == r[4] for r in rows)}
        assert spans[number-1] == {k: str(v) for k, v in expected.items()}
        assert all(row["interval"] == str(number) for row in trace[first:stop])
    print(f"PASS scalar replay of {len(trace)} disagreement rows, {len(spans)} intervals, "
          f"and {summary['n']*len(columns):,} one-channel substitutions")


if __name__ == "__main__":
    project = Path(__file__).resolve().parent
    validate(project, project/"evidence/diagnostics")
