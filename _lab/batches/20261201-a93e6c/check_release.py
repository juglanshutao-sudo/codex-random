"""Check this batch's release receipts in a Git checkout (Python 3.10+)."""
import json
import subprocess
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
RESEARCH_ROLES = {"sources", "methods", "reproduction"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def check_file(folder, relative):
    if not isinstance(relative, str) or not relative or not (folder / relative).resolve().is_relative_to(folder):
        raise ValueError(f"invalid project-relative path {relative!r}")
    if not (folder / relative).is_file():
        raise ValueError(f"missing file {relative}")


def inspect(folder, meta):
    if meta["project_path"] != folder.name or meta["batch_id"] != BATCH.name:
        raise ValueError("project path/batch mismatch")
    if meta["status"] != "已验收":
        raise ValueError(f"state: {meta['status']}")
    for field in ("demo", "review", "evidence"):
        check_file(folder, meta[field])
    if not meta.get("run") or not meta.get("verification"):
        raise ValueError("missing usage or verification command")
    reviewers = meta["reviewers"]
    names = {review["agent"] for review in reviewers}
    roles = {review["role"] for review in reviewers}
    if meta["owner"] in names or len(names) != len(reviewers) or not names:
        raise ValueError("reviewer identity conflicts")
    if meta["research"] and not RESEARCH_ROLES.issubset(roles):
        raise ValueError("research responsibilities incomplete")
    for review in reviewers:
        check_file(folder, review["report"])
        git("cat-file", "-e", review["reviewed_commit"] + ":" + folder.name + "/README.md")
    source = meta["code_version"]
    git("cat-file", "-e", source + ":" + folder.name + "/README.md")
    changes = git("diff", "--name-only", source, "HEAD", "--", folder.name).splitlines()
    prefix = folder.name + "/"
    changed_content = [p for p in changes if p != prefix + "project.json" and not p.startswith(prefix + "docs/reviews/")]
    if changed_content:
        raise ValueError("source version differs: " + ", ".join(changed_content))
    return True


def main():
    problems = []
    slots = {}
    research = demand = 0
    for path in sorted(ROOT.glob("*--a93e6c--p*/project.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        slot = meta["slot"]
        if slot in slots:
            problems.append(f"{slot}: duplicate slot")
        slots[slot] = meta["project_id"]
        try:
            inspect(path.parent, meta)
        except (ValueError, KeyError, subprocess.CalledProcessError) as exc:
            problems.append(f"{slot}: {exc}")
        else:
            research += bool(meta["research"])
            demand += bool(meta.get("demand_sources"))
    if set(slots) != {f"P{i:02}" for i in range(1, 17)} or len(set(slots.values())) != 16:
        problems.append("slot or ID coverage is incomplete")
    if research < 4 or demand < 4:
        problems.append(f"qualified research={research}, demand={demand}")
    if problems:
        raise SystemExit("\n".join(problems))
    print(f"Verified {len(slots)} source and review receipts, {research} research projects, {demand} with demand sources.")


if __name__ == "__main__":
    main()
