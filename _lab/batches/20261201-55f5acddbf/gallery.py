"""Build this batch's Markdown gallery from the project manifests in a checkout."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import quote


BATCH = "20261201-55f5acddbf"
RELATIVE_DIR = Path("_lab", "batches", BATCH)
SLOTS = tuple(f"P{n:02}" for n in range(1, 17))
CATEGORIES = {
    "A": "视觉与交互作品", "B": "游戏", "C": "实用独立软件", "D": "创作工具",
    "E": "AI 工作流应用", "F": "工程与科研", "G": "基础系统",
}
SKIP = {"_lab", "registry", "node_modules", "vendor", "build", "dist", "target",
        "__pycache__", "site-packages"}


def text(value):
    if isinstance(value, (str, int, float)):
        return " ".join(str(value).split())
    return ""


def inline(value):
    plain = text(value)
    return re.sub(r"([\\\[\]*_`<>])", r"\\\1", plain)


def code(value):
    ticks = max((len(group) for group in re.findall(r"`+", value)), default=0) + 1
    mark = "`" * ticks
    return f"{mark} {value} {mark}"


def discover(root):
    """Read manifests without descending into a project's bundled examples."""
    projects = {}
    for dirname, children, filenames in os.walk(root):
        children[:] = sorted(c for c in children if not c.startswith(".") and c not in SKIP)
        if "project.json" not in filenames:
            continue
        path = Path(dirname) / "project.json"
        owned_name = re.search(r"--55f5--(p\d\d)$", path.parent.name, flags=re.I)
        source = path.read_bytes()
        try:
            meta = json.loads(source)
        except (UnicodeError, json.JSONDecodeError) as error:
            if owned_name:
                raise ValueError(f"{path}: {error}") from error
            continue
        if not isinstance(meta, dict):
            if owned_name:
                raise ValueError(f"{path}: expected a project object")
            continue
        if meta.get("batch_id") != BATCH:
            if owned_name:
                raise ValueError(f"{path}: batch_id must be {BATCH}")
            continue
        slot = text(meta.get("slot")).upper()
        if slot not in SLOTS or (owned_name and owned_name[1].upper() != slot):
            raise ValueError(f"{path}: invalid or inconsistent slot {slot!r}")
        if slot in projects:
            raise ValueError(f"{slot} has two manifests: {projects[slot][0]} and {path}")
        projects[slot] = (path, meta, hashlib.sha256(source).hexdigest())
        children.clear()
    return projects


def path_values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from path_values(item)
    elif isinstance(value, dict):
        for key in ("path", "file", "directory", "url"):
            if key in value:
                yield from path_values(value[key])
                return
        for item in value.values():
            yield from path_values(item)


def local_path(project, root, name):
    """Accept project-relative and checkout-relative paths, confined to the checkout."""
    if not name or Path(name).is_absolute() or "://" in name or "\n" in name:
        return None
    for parent in (project, root):
        target = (parent / name).resolve()
        if target.is_relative_to(root) and target.exists():
            return target
    return None


def link(root, label, target):
    relative = os.path.relpath(target, root / RELATIVE_DIR)
    url = quote(relative, safe="/.-_")
    return f"[{inline(label)}]({url})"


def resources(root, folder, meta, slot):
    links = [link(root, "源码", folder), link(root, "项目记录", folder / "project.json")]
    seen = set()

    def add(label, path):
        if path and path not in seen and path.resolve().is_relative_to(root) and path.exists():
            seen.add(path)
            links.append(link(root, label, path))

    add("运行说明", folder / "README.md")
    for field, label in (("entry", "入口"), ("demo", "演示"), ("screenshot", "截图"),
                         ("screenshots", "截图"), ("review", "评审"), ("reviews", "评审"),
                         ("evidence", "证据")):
        for name in path_values(meta.get(field)):
            path = local_path(folder, root, name)
            if field == "entry" and not path:
                # Some manifests specify an invocation as the entry itself.
                if re.match(r"^(?:python(?:3)?|node|npm|cargo|go|make|bash|sh)\s+", name):
                    continue
                raise ValueError(f"{slot} entry {name!r} does not resolve in the checkout")
            add(label, path)
    for name, label in (("index.html", "体验入口"), ("demo", "演示"), ("examples", "示例"),
                        ("review.md", "评审"), ("REVIEW.md", "评审"), ("reviews", "评审"),
                        ("evidence", "证据")):
        add(label, folder / name)
    for name in ("preview.*", "evidence/desktop.*", "evidence/screenshot.*", "evidence/*desktop*.png"):
        candidate = next((p for p in sorted(folder.glob(name))
                          if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg", ".webp"}), None)
        if candidate:
            add("截图", candidate)
            break
    review_dir = root / RELATIVE_DIR / "reviews"
    for path in sorted(review_dir.glob(slot + "*")):
        add("评审", path)
    return " · ".join(links)


def render(root):
    projects = discover(root)
    missing = [slot for slot in SLOTS if slot not in projects]
    sections = {}
    for slot, (path, meta, digest) in sorted(projects.items()):
        category = text(meta.get("category")) or "待分类"
        category = re.split(r"[ \u3000·/:：—-]", category, maxsplit=1)[0]
        group = CATEGORIES.get(category, category)
        title = inline(meta.get("name") or meta.get("title") or path.parent.name)
        status = inline(meta.get("status")) or "项目记录未标注"
        version = inline(meta.get("version")) or "项目记录未标注"
        entry = [f"### {slot} · {title}", "", f"状态 {status}　·　版本 {version}", ""]
        summary = meta.get("summary") or meta.get("description") or meta.get("purpose")
        if summary:
            entry.extend([inline(summary), ""])
        mechanism = text(meta.get("mechanism") or meta.get("core_mechanism"))
        if mechanism and mechanism != text(summary):
            entry.extend(["核心机制 " + inline(mechanism), ""])
        run = list(path_values(meta.get("run")))
        if not run and text(meta.get("entry")).startswith(("python ", "python3 ", "node ")):
            run = [meta["entry"]]
        if run:
            entry.extend(["运行 " + " · ".join(code(s) for s in run), ""])
        entry.extend([resources(root, path.parent, meta, slot), "",
                      f"项目记录 SHA-256 `{digest}`", ""])
        sections.setdefault((category, group), []).extend(entry)
    lines = [f"# 批次 {BATCH}", "",
             f"已收录 {len(projects)} / 16 份项目记录。各项目的状态、版本和运行方式来自其元数据。", ""]
    navigation = [("report.md", "交付报告与优先体验"), ("receipt.md", "GitHub 回执"),
                  ("discovery.md", "立项比较与候选池"), ("verification.json", "整批实测记录")]
    links = [f"[{label}]({name})" for name, label in navigation
             if (root / RELATIVE_DIR / name).is_file()]
    if links:
        lines.extend([" · ".join(links), ""])
    for (_, group), entries in sorted(sections.items()):
        lines.extend([f"## {inline(group)}", "", *entries])
    if missing:
        lines.extend(["## 尚无项目记录的槽位", "", "、".join(missing), ""])
    lines.extend(["[重建与核验方法](MAINTENANCE.md)", ""])
    return "\n".join(lines), missing


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--check", action="store_true", help="verify README without writing it")
    parser.add_argument("--require-all", action="store_true", help="require metadata for P01–P16")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    output = root / RELATIVE_DIR / "README.md"
    try:
        if not output.parent.is_dir():
            raise ValueError(f"batch directory is absent under {root}")
        result, missing = render(root)
        if args.require_all and missing:
            raise ValueError("missing project.json for " + ", ".join(missing))
        encoded = result.encode()
        if args.check:
            if not output.is_file() or output.read_bytes() != encoded:
                raise ValueError("gallery is stale or absent; run gallery.py to rebuild")
        elif not output.is_file() or output.read_bytes() != encoded:
            with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as temporary:
                temporary.write(encoded)
            os.replace(temporary.name, output)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{len(SLOTS) - len(missing)}/16 manifests; {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
