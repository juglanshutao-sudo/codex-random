"""Verify this batch's frozen files, review relationships and evidence in a Git clone."""
import json
import re
import subprocess
from pathlib import Path


BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def check_links(page):
    for link in re.findall(r"\]\(([^)\s]+)\)", page.read_text()):
        if "://" not in link and not link.startswith("#"):
            target = link.split("#")[0]
            if target:
                assert (page.parent / target).exists(), (page, target)


def main():
    check_links(BATCH / "README.md")
    projects = sorted(ROOT.glob("*--ad33--p*/project.json"), key=lambda path: path.parent.name[-3:])
    slots = set()
    accepted = 0
    review_count = 0
    for metadata in projects:
        project = json.loads(metadata.read_bytes())
        directory = metadata.parent
        slot = project["slot"]
        assert project["batch_id"] == BATCH.name
        assert project["project_id"] == BATCH.name + "-" + slot
        assert project["owner"] == "/root/" + slot.lower()
        assert directory.name == project["path"] and slot not in slots
        slots.add(slot)
        for field in ("demo", "review", "evidence", "reproducibility", "research_brief"):
            assert (directory / project[field]).is_file(), (slot, field)
        signoff = directory / project["review"]
        check_links(signoff)
        number = int(slot[1:])
        roles = project["reviewers"]
        assert len(set(roles)) == (3 if number <= 4 else 1)
        for role in roles:
            final = BATCH / "reviews" / role / (slot + "-final.md")
            assert final.is_file() and project["owner"] != "/root/" + role
        review_count += len(roles)
        # Post-review discovery/acceptance links may change in the canonical metadata.
        changes = git("diff", "--name-only", project["source_revision"], "HEAD", "--", directory.name)
        assert set(changes.splitlines()) <= {metadata.relative_to(ROOT).as_posix()}, (slot, changes)
        accepted += int(project["accepted"])
        print(slot, project["version"], project["source_revision"][:12], project["status"])
    assert slots == {f"P{i:02d}" for i in range(1, 17)}
    assert review_count == 24
    print(f"{len(slots)} project trees, {review_count} independent reviews, {accepted} fully accepted")


if __name__ == "__main__":
    main()
