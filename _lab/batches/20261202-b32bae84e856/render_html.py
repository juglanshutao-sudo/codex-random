"""Render the offline browsing page. Run in a checkout containing all batch projects."""
from pathlib import Path
import json
from urllib.parse import quote
from gallery import HERE, ROOT, REGISTRATION, CATEGORIES, HIGHLIGHTS


def relative_file(directory, name):
    if not name or not isinstance(name, str):
        return ""
    path = directory / name
    if not path.is_file() or not path.resolve().is_relative_to(ROOT.resolve()):
        return ""
    return "../../../" + quote(path.relative_to(ROOT).as_posix())


def preview(directory, demo):
    d = directory / demo if demo else directory
    if d.suffix.lower() == ".wav" and d.is_file():
        data = {"audio": relative_file(directory, demo)}
        score = d.with_name("valves.svg")
        if score.is_file():
            data["image"] = relative_file(directory, str(score.relative_to(directory)))
        return data
    if d.suffix.lower() in {".png", ".jpg", ".webp", ".svg"} and d.is_file():
        return {"image": relative_file(directory, demo)}
    pngs = sorted(p for p in directory.rglob("*.png")
                  if p.is_file() and "evidence" in p.parts and not p.name.lower().startswith("mobile"))
    if pngs:
        shot = min(pngs, key=lambda p: ("desktop" not in p.name.lower(), "blind" not in p.name.lower(), len(str(p))))
        return {"image": relative_file(directory, str(shot.relative_to(directory)))}
    if d.suffix in {".txt", ".cif", ".csv", ".json", ".md"} and d.is_file():
        excerpt = d.read_text(encoding="utf-8", errors="replace").splitlines()
        return {"excerpt": "\n".join(line[:180] for line in excerpt[:14])}
    return {}


def collect():
    approvals_path = HERE / "acceptance.json"
    approvals = json.loads(approvals_path.read_text()) if approvals_path.exists() else {}
    result = []
    for item in REGISTRATION["slots"]:
        slot = item["slot"]
        directory = ROOT / item["path"]
        record = directory / "project.json"
        meta = json.loads(record.read_text()) if record.is_file() else {}
        accepted = approvals.get(slot, {})
        title = meta.get("title") or next((s.removeprefix("## ").strip() for s in
                                         (HERE/"briefs"/(slot+".md")).read_text().splitlines()
                                         if s.startswith("## ")), slot)
        result.append(dict(slot=slot, title=title, category=CATEGORIES[item["category"]],
                           stage=accepted.get("status") or meta.get("status") or "已登记",
                           accepted=accepted.get("accepted") is True,
                           mechanism=meta.get("core_mechanism",""), run=meta.get("run",""),
                           demo=relative_file(directory,meta.get("demo")),
                           sample=relative_file(directory,HIGHLIGHTS[slot]["path"]),
                           sample_label=HIGHLIGHTS[slot]["label"],
                           readme=relative_file(directory,"README.md") or "briefs/"+slot+".md",
                           path=item["path"], review=accepted.get("review",""),
                           **preview(directory, meta.get("demo",""))))
    return result


def main():
    dataset = json.dumps(collect(), ensure_ascii=False).replace("<", r"\u003c")
    template = (HERE/"gallery-template.html").read_text()
    (HERE/"index.html").write_text(template.replace("{{PROJECTS}}", dataset))


if __name__ == "__main__":
    main()
