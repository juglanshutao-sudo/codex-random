"""Check traceability and assembled evidence for this batch after integration."""
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    files = sorted(ROOT.glob("*--33bd978d--p*/project.json"))
    check(len(files) == 16, f"expected 16 records, found {len(files)}")
    receipt = json.loads((HERE / "receipt.json").read_text())
    check(receipt["batch_id"] == BATCH and receipt["project_count"] == 16, "release receipt")
    slots = set()
    research = demand = 0
    for source in files:
        data = json.loads(source.read_text())
        slot = data["slot"]
        project = source.parent
        check(slot not in slots, f"duplicate {slot}")
        slots.add(slot)
        saved = receipt["projects"][slot]
        check(saved["reviewed_revision"] == data["code_revision"] and saved["path"] == project.name, slot + " release pin")
        check(hashlib.sha256(source.read_bytes()).hexdigest() == saved["metadata_sha256"], slot + " metadata hash")
        tree = subprocess.check_output(["git", "rev-parse", receipt["verified_main_delivery"] + ":" + project.name],
                                       cwd=ROOT, text=True).strip()
        check(tree == saved["tree"], slot + " saved Git tree")
        check(data["project_id"] == BATCH + "-" + slot and data["project_path"] == project.name, slot)
        check(data["claim_sequence"] == 80 + int(slot[1:]), slot + " claim sequence")
        check(data["status"] == "研发与独立审查通过", slot + " pending")
        evidence = [data["demo"], data["review"], data["stage_log"], "README.md"]
        reports = data["independent_reviews"]
        reviewers = {r["reviewer"] for r in reports}
        check(data["owner"] not in reviewers, slot + " author self review")
        minimum = 3 if data["research"] else 1
        check(len(reviewers) >= minimum, f"{slot} requires {minimum} independent reviewers")
        research += int(data["research"])
        demand += int(data["demand_evidenced"])
        for report in reports:
            evidence.append(report["path"])
        for path in evidence:
            file = (project / path).resolve()
            check(file.is_relative_to(project) and file.is_file() and file.stat().st_size, slot + ": " + path)
        check(len(data["code_revision"]) == 40, slot + " missing code revision")
        subprocess.run(["git", "cat-file", "-e", data["code_revision"] + "^{commit}"], cwd=ROOT, check=True)
        subprocess.run(["git", "cat-file", "-e", data["code_revision"] + ":" + project.name], cwd=ROOT, check=True)
        check(data["verified_artifacts"], slot + " missing artifact hashes")
        for rel, digest in data["verified_artifacts"].items():
            file = (project / rel).resolve()
            check(file.is_relative_to(project) and file.is_file(), f"{slot} missing {rel}")
            check(hashlib.sha256(file.read_bytes()).hexdigest() == digest, f"{slot} artifact changed: {rel}")
    check(slots == {f"P{i:02}" for i in range(1,17)}, "slot coverage")
    check(research >= 4 and demand >= 4, "quota")
    print(f"{BATCH}: 16 project records, {research} research, {demand} documented demand; all linked local evidence exists and recorded artifacts match.")


if __name__ == "__main__":
    main()
