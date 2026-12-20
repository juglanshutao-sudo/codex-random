"""Run the P05 R1 independent CLI acceptance in new, isolated directories."""
import argparse
import csv
import shutil
import subprocess
import sys
from pathlib import Path

from review_fixture import (CROP, SAMPLES, damage_deflate, fingerprint, generate,
                            inventory, read_json, verify_coordinates, verify_scalar, write_json)


class VerificationError(Exception):
    pass


def require(value, message):
    if not value:
        raise VerificationError(message)


class Run:
    def __init__(self, cli, work, candidate):
        self.cli = cli.resolve()
        self.work = work
        self.candidate = candidate
        self.log = []
        work.mkdir()

    def command(self, *args, success=None):
        args = list(map(str, args))
        result = subprocess.run([sys.executable, "-B", str(self.cli), *args], cwd=self.work,
                                text=True, capture_output=True, timeout=60)
        row = {"args": args, "rc": result.returncode, "stdout": result.stdout,
               "stderr": result.stderr}
        self.log.append(row)
        if success is not None:
            require((result.returncode == 0) == success, f"Unexpected command result: {row}")
            if self.candidate and not success:
                require("Traceback (" not in result.stderr and result.stderr.strip(),
                        f"Expected a concise failure diagnostic: {row}")
        return row

    def setup(self):
        self.command("init", "raw", "roll.json", "--linear", success=True)
        for selection in SAMPLES:
            self.command("set", "roll.json", *selection, success=True)
        for index in range(1, 5):
            self.command("set", "roll.json", f"{index:02}", "--crop", *CROP, success=True)
        self.command("lock", "roll.json", success=True)

    def finished(self):
        write_json(self.work / "commands.json", self.log)


def positives_equal(reference, tested, frames):
    for index in frames:
        name = f"positive-{index:02}.tif"
        require(fingerprint(reference / name) == fingerprint(tested / name),
                f"Unexpected difference in {name} at {tested}")


def unavailable(run, label, state, entered_raw, observed_raw, reference):
    dest = run.work / label
    response = run.command("export", "roll.json", label, success=run.candidate)
    if not run.candidate:
        require(not dest.exists(), f"Failure left a partial {label}")
        return {"rc": response["rc"], "stderr": response["stderr"]}
    positives_equal(reference, dest, (1, 2, 4))
    reported = {f["frame"]: f for f in read_json(dest / "report.json")["frames"]}
    healthy = {f["frame"]: f for f in read_json(reference / "report.json")["frames"]}
    # Legacy reference reports lack the newer trace fields. Compare their public
    # result fields, including all measured channel counts and file decisions.
    for fid in ("01", "02", "04"):
        for key in ("status", "issues", "guidance", "counts", "border", "positive", "flags"):
            require(reported[fid][key] == healthy[fid][key], f"{label} changed healthy {fid}/{key}")
    item = reported["03"]
    require(item["status"] == "BYPASS" and item["source_state"] == state, f"Bad state: {item}")
    require(item["source_sha256"] == entered_raw and item["observed_sha256"] == observed_raw,
            f"Cannot trace input identity: {item}")
    for key in ("counts", "border", "positive", "flags"):
        require(key in item and item[key] is None, f"Spurious measurement or file in {label}: {key}")
    for key in ("issues", "guidance", "diagnostic"):
        require(bool(item.get(key)), f"Missing recovery information in {label}: {key}")
    for name in ("positive-03.tif", "flags-03.tif"):
        require(not (dest / name).exists(), f"Missing pixels yielded {name}")
    with (dest / "locations.csv").open(encoding="utf8", newline="") as stream:
        require(all(row["frame"] != "03" for row in csv.DictReader(stream)),
                f"{label} reported source coordinates without source pixels")
    with (dest / "rescan.csv").open(encoding="utf8", newline="") as stream:
        bypass = [r for r in csv.DictReader(stream) if r["frame"] == "03"]
    require(len(bypass) == 1 and bypass[0]["decision"] == "BYPASS" and bypass[0]["reason"],
            f"Incomplete operator record: {bypass}")
    replay = label + "-reopened"
    run.command("export", f"{label}/recipe.json", replay, success=True)
    require(inventory(dest) == inventory(run.work / replay), f"{label} failed on fresh-process replay")
    return {"rc": response["rc"], "frame": item, "csv_decision": bypass[0]}


def mutate_recipe(recipe, mode):
    if mode == "array-root":
        return []
    if mode == "edited-gain":
        recipe["lock"]["gain"][1] *= .55
    elif mode == "one-gain":
        recipe["lock"]["gain"] = [1.]
    elif mode == "lost-measurement":
        del recipe["lock"]["measurements"]["base_a"]
    elif mode == "bad-base":
        recipe["lock"]["base"] = [.86, .8, .81]
    elif mode == "bad-pair":
        recipe["lock"]["pair_delta_OD"] = [.01, .01, .01]
    elif mode == "lost-crop":
        del recipe["frames"][2]["crop"]
    else:
        raise ValueError(mode)
    return recipe


def faults(run, correct, reference, prefix):
    summary = {}
    accepted_in_old_version = {"edited-gain", "one-gain", "lost-measurement", "bad-base", "bad-pair"}
    for label in sorted(accepted_in_old_version | {"lost-crop", "array-root", "incomplete-json"}):
        path = correct.parent / f"fault-{prefix}-{label}.json"
        if label == "incomplete-json":
            path.write_text('{"format":"rollbase/1",', encoding="utf8")
        else:
            write_json(path, mutate_recipe(read_json(correct), label))
        # Place the mutation next to the original; all relative raw paths remain valid.
        file = path.relative_to(run.work)
        output = prefix + "-out-" + label
        valid = not run.candidate and label in accepted_in_old_version
        before = fingerprint(path)
        result = run.command("export", file, output, success=valid)
        if valid:
            changed = [i for i in range(1, 5)
                       if fingerprint(run.work / output / f"positive-{i:02}.tif") !=
                       fingerprint(reference / f"positive-{i:02}.tif")]
            require(label not in {"edited-gain", "one-gain"} or changed == [1, 2, 3, 4],
                    f"Baseline did not reproduce green gain corruption: {label}")
        else:
            changed = []
            require(not (run.work / output).exists(), f"Published invalid recipe: {label}")
        if label in {"array-root", "incomplete-json"}:
            run.command("list", file, success=False)
        require(fingerprint(path) == before, "Failed export edited a recipe")
        summary[label] = {"rc": result["rc"], "changed_positives": changed, "stderr": result["stderr"]}
        if run.candidate and label == "edited-gain":
            # Restore measurements through the public lock command and verify the
            # authoritative TIFFs actually lead back to the intended positives.
            run.command("lock", file, success=True)
            recovered = prefix + "-remeasured"
            run.command("export", file, recovered, success=True)
            positives_equal(reference, run.work / recovered, (1, 2, 3, 4))
            summary[label]["remeasured_positives_match"] = 4
        path.unlink()
    return summary


def happy_and_changed(run):
    work = run.work
    raw = work / "raw"
    generate(raw)
    source_before = inventory(raw)
    run.setup()
    run.command("export", "roll.json", "edition", success=True)
    run.command("export", "edition/recipe.json", "reopened", success=True)
    edition = work / "edition"
    original = inventory(edition)
    require(original == inventory(work / "reopened"), "Fresh-process re-export differs")
    statuses = [f["status"] for f in read_json(edition / "report.json")["frames"]]
    require(statuses == ["OK", "OK", "RESCAN", "OK"], f"Original decisions: {statuses}")
    summary = {
        "input_sha256": source_before,
        "export_sha256": original,
        "reopened_files_identical": len(original),
        "original_frame_statuses": statuses,
        "original_coordinates": verify_coordinates(edition),
        "scalar_rgb16": verify_scalar(raw, edition),
    }
    run.command("trial", "roll.json", "02", "manual", "--span", .82, success=True)
    run.command("export", "manual/recipe.json", "adjusted", success=True)
    positives_equal(edition, work / "adjusted", (1, 3, 4))
    require(fingerprint(work / "adjusted/positive-02.tif") != original["positive-02.tif"],
            "Manual frame trial did not change the target")
    run.command("set", "manual/recipe.json", "02", "--shared-span", success=True)
    run.command("lock", "manual/recipe.json", success=True)
    run.command("export", "manual/recipe.json", "rollback", success=True)
    positives_equal(edition, work / "rollback", (1, 2, 3, 4))
    run.command("set", "roll.json", "03", "--bypass", "on", success=True)
    run.command("lock", "roll.json", success=True)
    run.command("export", "roll.json", "skip-readable", success=True)
    readable = work / "skip-readable"
    positives_equal(edition, readable, (1, 2, 4))
    item = next(f for f in read_json(readable / "report.json")["frames"] if f["frame"] == "03")
    require(item["status"] == "BYPASS" and item["positive"] is None and not (readable / "positive-03.tif").exists(),
            f"Readable bypass still exported a positive: {item}")
    require(item["counts"]["sensor_dark"] == [0, 0, 2], "Readable bypass lost measured flags")
    require(fingerprint(readable / "flags-03.tif") == original["flags-03.tif"], "Readable bypass differs")
    defective = raw / "strip 7.tif"
    saved = defective.read_bytes()
    defective.write_bytes(saved[:90])
    changed_raw = inventory(raw)
    summary["changed"] = unavailable(run, "skip-changed", "changed", source_before[defective.name],
                                     changed_raw[defective.name], edition)
    active = run.command("export", "edition/recipe.json", "active-bad", success=False)
    require(not (work / "active-bad").exists() and inventory(raw) == changed_raw,
            "Active source failure changed input or left a partial proof")
    summary["active_digest_mismatch"] = active["stderr"]
    defective.unlink()
    missing = inventory(raw)
    summary["missing"] = unavailable(run, "skip-missing", "missing", source_before[defective.name], None, edition)
    require(inventory(raw) == missing, "Missing source was filled in or other raw was modified")
    defective.write_bytes(saved)
    run.command("set", "roll.json", "03", "--bypass", "off", success=True)
    run.command("lock", "roll.json", success=True)
    run.command("export", "roll.json", "recovered", success=True)
    require(inventory(work / "recovered") == original, "Restoring the input and re-enabling differs")
    summary["corruption"] = faults(run, work / "roll.json", edition, "native")
    require(inventory(edition) == original and inventory(raw) == source_before, "Original input/proof changed")
    require(not any(p.is_dir() and p.name.startswith(".") for p in work.iterdir()), "Incomplete temp staging remains")
    return summary


def compressed(run, reference):
    raw = run.work / "raw"
    generate(raw)
    filename = "strip 7.tif"
    decoder = damage_deflate(raw / filename)
    before = inventory(raw)
    run.setup()
    active = run.command("export", "roll.json", "required", success=False)
    require(not (run.work / "required").exists(), "Partial proof after active decode failure")
    run.command("set", "roll.json", "03", "--bypass", "on", success=True)
    run.command("lock", "roll.json", success=True)
    result = unavailable(run, "skip-unreadable", "unreadable", before[filename], before[filename], reference)
    require(inventory(raw) == before, "Decoder or bypass modified checked input files")
    return {"decoder_failure": decoder, "active_error": active["stderr"], "bypass": result}


def legacy(run, baseline):
    src = baseline / "edition"
    shutil.copytree(src, run.work / "edition")
    shutil.copytree(baseline / "raw", run.work / "raw")
    edition = run.work / "edition"
    before = inventory(edition)
    raw_before = inventory(run.work / "raw")
    run.command("export", "edition/recipe.json", "old-replayed", success=True)
    replay = run.work / "old-replayed"
    names = [n for n in before if n.startswith(("positive-", "flags-")) or
             n in {"contact.jpg", "locations.csv", "rescan.csv"}]
    for name in names:
        require(before[name] == fingerprint(replay / name), f"Valid archived recipe changes {name}")
    result = faults(run, edition / "recipe.json", src, "legacy")
    require(before == inventory(edition) and raw_before == inventory(run.work / "raw"),
            "Candidate altered legacy edition or raw inputs")
    return {"unchanged_legacy_artifacts": names, "corrupt_legacy": result}


def one(cli, directory, candidate, tests):
    run = Run(cli, directory, candidate)
    try:
        out = tests(run)
        write_json(directory / "results.json", out)
        return out
    finally:
        run.finished()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path, help="Original frozen rollbase.py")
    parser.add_argument("--candidate", type=Path, help="Candidate rollbase.py; omit for historical baseline only")
    parser.add_argument("--out", required=True, type=Path, help="New output directory for scans, logs and proofs")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        parser.error("Output already exists. Choose a new directory.")
    for cli in [args.baseline, args.candidate]:
        if cli is not None and not cli.is_file():
            parser.error(f"CLI does not exist: {cli}")
    out.mkdir()
    baseline_home = out / "baseline"
    base = one(args.baseline, baseline_home, False, happy_and_changed)
    base_decode = one(args.baseline, out / "baseline-decode", False,
                      lambda run: compressed(run, baseline_home / "edition"))
    result = {"baseline_cli_sha256": fingerprint(args.baseline),
              "mode": "baseline-only", "baseline_codes": base["scalar_rgb16"],
              "baseline_decode_error": base_decode["decoder_failure"]}
    if args.candidate:
        cand_home = out / "candidate"
        candidate = one(args.candidate, cand_home, True, happy_and_changed)
        require(candidate["input_sha256"] == base["input_sha256"], "Versions saw different baseline inputs")
        positives_equal(baseline_home / "edition", cand_home / "edition", (1, 2, 3, 4))
        decoded = one(args.candidate, out / "candidate-decode", True,
                      lambda run: compressed(run, baseline_home / "edition"))
        old = one(args.candidate, out / "candidate-legacy", True, lambda run: legacy(run, baseline_home))
        result.update(mode="candidate-accepted", candidate_cli_sha256=fingerprint(args.candidate),
                      identical_reopen=candidate["reopened_files_identical"], candidate_codes=candidate["scalar_rgb16"],
                      source_states=[candidate["changed"]["frame"]["source_state"],
                                     candidate["missing"]["frame"]["source_state"],
                                     decoded["bypass"]["frame"]["source_state"]],
                      legacy_preserved=len(old["unchanged_legacy_artifacts"]))
    write_json(out / "summary.json", result)
    print(result)


if __name__ == "__main__":
    try:
        main()
    except (VerificationError, ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Independent verification failed: {exc}")
