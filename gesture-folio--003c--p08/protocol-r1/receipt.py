"""Compare two evaluator revisions using only ZIP files generated in this process."""
import argparse
from collections import Counter
from dataclasses import dataclass, field
import hashlib
import itertools
import json
import multiprocessing
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from unittest.mock import patch
import warnings
import zipfile

# Independent transcription of the protocol. Never import these from either evaluator.
KNOWN = "arrow caret check circle rectangle triangle v x".split()
OTHER = "delete_mark left_curly_brace left_sq_bracket pigtail question_mark right_curly_brace right_sq_bracket star".split()
SPEEDS = ("fast", "medium", "slow")
TRAIN = tuple(itertools.product(range(2, 8), SPEEDS, KNOWN, (1,)))
HELD = tuple(itertools.product(range(8, 12), SPEEDS, KNOWN + OTHER, range(1, 11)))
PIN = "c5d81282e46571d813fdcab06d67ef96c848c736922deaba5189a9658b1e43f6"
FIRST = (8, "fast", "arrow", 1)


@dataclass
class Case:
    name: str
    old: str
    new: str
    replacements: dict = field(default_factory=dict)  # A value of None removes the cell.
    extras: tuple = ()
    metadata: dict = field(default_factory=dict)      # One altered XML, with its filename intact.
    points_mode: str = "distinct"


def controls():
    return [
        Case("complete", "accept", "accept"),
        Case("legal_exclusions", "accept", "accept",
             extras=((1, "fast", "arrow", 1), (3, "slow", "check", 6), (4, "medium", "star", 1))),
        Case("training_duplicate", "accept", "reject", {TRAIN[0]: TRAIN[1]}),
        Case("held_out_duplicate", "accept", "reject", {FIRST: HELD[1]}),
        Case("four_margins_preserved", "accept", "reject", {
            FIRST: (8, "slow", "caret", 1), (9, "slow", "caret", 10): (9, "fast", "arrow", 10)}),
        Case("unexpected_label_at_count", "accept", "reject", {FIRST: (8, "fast", "invented", 1)}),
        Case("trial_11_at_count", "accept", "reject", {FIRST: (8, "fast", "arrow", 11)}),
        Case("missing_held_out", "reject", "reject", {FIRST: None}),
        Case("extra_writer", "accept", "reject", extras=((12, "slow", "circle", 1),)),
        Case("extra_speed", "accept", "reject", extras=((8, "rapid", "circle", 1),)),
        Case("extra_malformed_recording", "accept", "reject", extras=((8, "slow", "bad-label", 1),)),
        *[Case("xml_" + key.lower(), "reject", "reject", metadata={key: val})
          for key, val in (("Subject", 9), ("Speed", "slow"), ("Number", 7))],
        Case("exact_coordinate_match", "accept", "accept", points_mode="exact"),
        Case("near_translated_reversed", "accept", "accept", points_mode="decoys"),
    ]


def entry(cell):
    writer, speed, label, trial = cell
    return f"xml_logs/s{writer:02d}/{speed}/{label}{trial:02d}.xml"


def coordinates(index):
    x, y = 5 * index, 7 * index
    return [[x, y], [x + 3, y + 1], [x + 4, y + 6]]


def strokes(mode, index):
    # The first training row supplies the reference for these held-out controls.
    if mode == "exact" and index == len(TRAIN):
        return coordinates(0)
    if mode == "decoys":
        points = coordinates(0)
        if index == len(TRAIN):
            points[1][1] += 1
            return points
        if index == len(TRAIN) + 1:
            return [[x + 1, y + 2] for x, y in points]
        if index == len(TRAIN) + 2:
            return list(reversed(points))
    return coordinates(index)


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def coverage(original, actual):
    actual_keys, required = set(actual), set(original)
    return [len(actual), len(actual_keys), len(required - actual_keys), len(actual_keys - required)]


def write_fixture(case, path):
    cells = []
    for original in (TRAIN, HELD):
        selected = [case.replacements.get(key, key) for key in original]
        cells.append([key for key in selected if key is not None])
    training, held = cells
    margins_match = all(Counter(c[d] for c in held) == Counter(c[d] for c in HELD) for d in range(4))
    if case.name == "four_margins_preserved" and (not margins_match or len(set(held)) != 1918):
        raise AssertionError("The diagonal negative control must preserve all four margins and omit two keys")

    members, rows = [], [[], []]
    for index, cell in enumerate(training + held + list(case.extras)):
        writer, speed, label, trial = cell
        attrs = {"Subject": writer, "Speed": speed, "Number": trial}
        if cell == FIRST:
            attrs.update(case.metadata)
        points = strokes(case.points_mode, index)
        tag = " ".join(f'{k}="{v}"' for k, v in attrs.items())
        children = "".join(f'<Point X="{x}" Y="{y}"/>' for x, y in points)
        name = entry(cell)
        members.append((name, f"<Gesture {tag}>{children}</Gesture>"))
        if index < len(training) + len(held):
            rows[index >= len(training)].append(
                {"id": name, "writer": f"{writer:02d}", "label": label, "points": points})
    if case.name == "legal_exclusions":
        members += [("xml_logs/s01/", ""), ("xml_logs/README.txt", "synthetic auxiliary metadata")]

    # Reverse discovery order. Fixed metadata and uncompressed bytes make digests reproducible.
    with zipfile.ZipFile(path, "w") as archive, warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Duplicate name: ", category=UserWarning, module="zipfile")
        for name, payload in reversed(members):
            info = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o600 << 16
            archive.writestr(info, payload.encode("ascii"))
    for group in rows:
        group.sort(key=lambda row: row["id"])
    details = {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "training": coverage(TRAIN, training), "held_out": coverage(HELD, held),
        "extra_recordings": len(case.extras), "held_out_margins_match": margins_match,
    }
    expected = {
        "id_hashes": [fingerprint([row["id"] for row in group]) for group in rows],
        "rows_hash": fingerprint(rows),
        "overlap": int(case.points_mode == "exact"),
    }
    return details, expected


def check_rejection(case, revision, details, message):
    if case.metadata:
        correct = message == f"file/metadata mismatch: {entry(FIRST)}"
    elif revision == "baseline":
        correct = case.name == "missing_held_out" and message == "unexpected split sizes"
    else:
        # Coverage columns: input rows, distinct keys, required missing, unexpected distinct.
        groups = [details["training"], details["held_out"]]
        quantities = {
            "missing": sum(group[2] for group in groups),
            "duplicate": sum(group[0] - group[1] for group in groups),
            "unexpected": details["extra_recordings"] + sum(group[3] for group in groups),
        }
        wanted = {category: n for category, n in quantities.items() if n}
        diagnosed = {category: int(n) for category, n in
                     re.findall(r"\b(missing|duplicate|unexpected) ([0-9]+)\b", message)}
        correct = message.startswith("protocol cells: ") and diagnosed == wanted
    if not correct:
        raise AssertionError(f"{revision} {case.name}: wrong rejection stage or counts: {message}")


def measure(job):
    project, revision, temp, inputs = job
    sys.path.insert(0, str(project))
    import evaluate
    if Path(evaluate.__file__).resolve() != project / "evaluate.py" or evaluate.SHA256 != PIN:
        raise AssertionError(f"{revision}: unexpected source or production digest")

    # Exercise the normal command before altering any module state in this worker.
    complete = temp / "complete.zip"
    gate = subprocess.run(
        [sys.executable, "-B", str(project / "evaluate.py"), str(complete)],
        cwd=project, capture_output=True, text=True, check=False)
    if gate.returncode == 0 or PIN not in gate.stderr or inputs["complete"][0]["sha256"] not in gate.stderr:
        raise AssertionError(f"{revision}: production command did not report the two digests")

    results = {}
    for case in controls():
        details, expected = inputs[case.name]
        path = temp / (case.name + ".zip")
        if hashlib.sha256(path.read_bytes()).hexdigest() != details["sha256"]:
            raise AssertionError(f"{case.name}: fixture bytes changed between readers")
        want = case.old if revision == "baseline" else case.new
        with patch.object(evaluate, "SHA256", details["sha256"]):
            try:
                training, held = evaluate.dataset(path)
            except ValueError as exc:
                if want == "accept":
                    raise AssertionError(f"{revision} {case.name}: unexpected rejection: {exc}") from exc
                message = str(exc)
                check_rejection(case, revision, details, message)
                results[case.name] = {"status": "reject", "reason": message} if revision == "candidate" else "reject"
                continue
        if want != "accept":
            raise AssertionError(f"{revision} {case.name}: unexpectedly accepted")
        ids = [fingerprint([r["id"] for r in group]) for group in (training, held)]
        if ids != expected["id_hashes"]:
            raise AssertionError(f"{revision} {case.name}: observed IDs or row order differ")
        if case.new == "accept" and fingerprint([training, held]) != expected["rows_hash"]:
            raise AssertionError(f"{revision} {case.name}: synthetic sample payloads changed")
        if revision == "candidate":
            summary = evaluate.protocol_summary(training, held)
            if [summary[k] for k in ("training_cells", "held_out_cells", "known_held_out_cells",
                                     "unknown_held_out_cells")] != [144, 1920, 960, 960]:
                raise AssertionError(f"{case.name}: protocol summary denominator mismatch")
            if summary["raw_coordinate_overlap"] != dict.fromkeys(
                    ["shared_sequences", "training_records", "held_out_records", "cross_split_pairs"],
                    expected["overlap"]):
                raise AssertionError(f"{case.name}: unexpected coordinate overlap counts")
            results[case.name] = {"status": "accept", "overlap": summary["raw_coordinate_overlap"]}
        else:
            results[case.name] = "accept"
    return revision, {
        "evaluate_py_sha256": hashlib.sha256((project / "evaluate.py").read_bytes()).hexdigest(),
        "production_command_on_complete": "rejected at original SHA256 gate",
        "controls": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-project", required=True, type=Path)
    parser.add_argument("--candidate-project", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="gesture-folio-synthetic-") as work:
        temp = Path(work)
        inputs = {c.name: write_fixture(c, temp / (c.name + ".zip")) for c in controls()}
        jobs = [(project.resolve(), revision, temp, inputs) for revision, project in (
            ("baseline", args.baseline_project), ("candidate", args.candidate_project))]
        with multiprocessing.get_context("spawn").Pool(2, maxtasksperchild=1) as workers:
            versions = dict(workers.map(measure, jobs))
    results = {revision: values.pop("controls") for revision, values in versions.items()}
    print(json.dumps({
        "scope": "synthetic only", "production_sha256": PIN,
        "coverage_columns": ["rows", "unique", "required_missing", "unexpected_distinct"],
        "required": {"training": 144, "held_out_known": 960, "held_out_unknown": 960},
        "versions": versions,
        "controls": {c.name: {**inputs[c.name][0], **{rev: result[c.name] for rev, result in results.items()}}
                     for c in controls()},
    }, indent=2))


if __name__ == "__main__":
    main()
