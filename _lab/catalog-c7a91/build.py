"""Build this batch's fallback gallery from one immutable delivery tree."""
import argparse
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
BATCH = "20261202-c7a91"
RESERVED = {".github", "_lab", "registry"}


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


# Dependency and test fixtures often carry a project.json of their own.
# Only look outside these implementation directories for independent projects.
FIXTURE_DIRS = {"fixture", "fixtures", "__fixtures__", "testdata", "test-data",
                "tests", "test", "__tests__", "node_modules", ".venv", "vendor"}


def tree(revision, historical=()):
    directories = {}
    all_files = {}
    for record in git("ls-tree", "-rtz", revision).split(b"\0"):
        if not record:
            continue
        header, raw = record.split(b"\t", 1)
        _, kind, oid = header.decode().split()
        path = raw.decode()
        if path.split("/", 1)[0] in RESERVED:
            continue
        if kind == "tree":
            directories[path] = oid
        elif kind == "blob":
            all_files[path] = oid

    # Manifests can live below team, language or batch folders. Keep the
    # original directory paths; identical leaf names are independent projects.
    projects = {d for d in directories if d + "/project.json" in all_files
                and not FIXTURE_DIRS.intersection(x.lower() for x in d.split("/"))}
    projects.update(d for d in historical if d in directories)
    containers = {p for d in projects for p in ancestors(d)}

    # Legacy and as-yet undocumented projects can live at the root or as the
    # immediate child of projects/. A grouping directory with project children
    # is navigation, not a project. Historical entries remain explicit above.
    for d in directories:
        parts = d.split("/")
        is_layout_root = len(parts) == 1 or (len(parts) == 2 and parts[0] == "projects")
        if is_layout_root and d != "projects" and d not in containers:
            if not FIXTURE_DIRS.intersection(x.lower() for x in parts):
                projects.add(d)

    blobs = defaultdict(dict)
    for path, oid in all_files.items():
        for parent in ancestors(path):
            if parent in projects:
                blobs[parent][path[len(parent) + 1:]] = oid
                break
    return {d: directories[d] for d in projects}, blobs


def ancestors(path):
    """Containing directories, from nearest to outermost."""
    while "/" in path:
        path = path.rsplit("/", 1)[0]
        yield path


def first_text(record, *keys):
    for key in keys:
        value = record.get(key)
        if isinstance(value, (str, int, float)) and str(value).strip():
            return str(value).strip()
        if isinstance(value, list) and all(isinstance(x, str) for x in value):
            if value:
                return "、".join(value)
    return ""


def readme_excerpt(source, folder):
    title = re.search(r"(?m)^#\s+(.+)$", source)
    lines = [p.strip() for p in re.split(r"\n\s*\n", source) if p.strip()]
    description = next((p for p in lines if p[0] not in "#[!`|<>-*"), "")
    return {"title": title.group(1).strip() if title else folder,
            "summary": " ".join(description.split())[:220]}


def as_target(value, folder, files):
    if not isinstance(value, str) or not value.strip():
        return ""
    value = value.strip()
    try:
        url = urlsplit(value)
    except ValueError:
        return ""
    if url.scheme in {"http", "https"} and url.netloc:
        return value
    base = value.partition("#")[0].removeprefix("./")
    if base in files:
        return f"{folder}/{base}"
    if base.startswith(folder + "/") and base[len(folder) + 1:] in files:
        return base
    return ""


def values(record, keys):
    """Find explicit file/URL references across common nested manifest shapes."""
    if isinstance(record, list):
        for item in record:
            yield from values(item, keys)
    if isinstance(record, dict):
        for key, item in record.items():
            if key.lower() in keys:
                items = item if isinstance(item, list) else [item]
                for elem in items:
                    if isinstance(elem, str):
                        yield elem
                    elif isinstance(elem, dict):
                        yield from values(elem, {"file", "path", "url", "href", "report"})
            if isinstance(item, (dict, list)):
                yield from values(item, keys)


def project(folder, oid, files, cache):
    readme = next((f for f in files if f.lower() == "readme.md"), "")
    manifest = "project.json" if "project.json" in files else ""
    old = cache.get(folder, {})
    if not old or old.get("readme_blob") != files.get(readme):
        old = {}
    meta = {}
    if manifest:
        try:
            meta = json.loads(git("cat-file", "blob", files[manifest]))
        except (UnicodeError, ValueError) as e:
            raise SystemExit(f"{folder}/{manifest}: {e}") from e
        if not isinstance(meta, dict):
            raise SystemExit(f"{folder}/{manifest}: expected a JSON object")
    title = first_text(meta, "name", "title", "project_name", "display_name")
    summary = first_text(meta, "summary", "description", "core_mechanism", "mechanism",
                         "one_liner", "pitch", "purpose", "main_user_action")
    fallback = old
    if not old and readme and (not title or not summary):
        fallback = readme_excerpt(git("cat-file", "blob", files[readme]).decode("utf8"), folder)
    category = first_text(meta, "category", "categories", "type", "kind", "discipline")
    if not meta and not old and not readme:
        category = "待归类目录"
    status = first_text(meta, "status", "state", "delivery_status", "release_status")
    batch = first_text(meta, "batch_id", "batch")
    if not batch and "--c7a91--" in folder:
        batch = BATCH
    record = {
        "directory": folder, "git_tree": oid, "title": title or fallback.get("title", folder),
        "summary": summary or fallback.get("summary", "") or "详见项目目录。",
        "category": category or old.get("category") or "其他",
        "status": status or old.get("status") or ("历史收录" if old else "状态未声明"),
        "batch": batch, "sources": {}, "links": {},
    }
    if manifest:
        record["manifest"] = meta
        record["sources"][manifest] = files[manifest]
    if readme:
        record["sources"][readme] = files[readme]
        record["links"]["guide"] = f"{folder}/{readme}"
    def link(key, aliases, fallback_paths):
        for item in [*values(meta, set(aliases.split())), *fallback_paths]:
            target = as_target(item, folder, files)
            if target:
                record["links"][key] = target
                return
    link("run", "run entry entrypoint entry_point download artifact", [
        old.get("run"), "index.html", "dist/index.html"])
    demo_files = [p for p in sorted(files) if re.search(
        r"(?:^|/)(?:preview|demo|desktop|screenshot|示例)[^/]*\.(?:png|webp|gif|mp4|svg|jpg|html)$", p, re.I)]
    link("demo", "demo preview screenshot screenshots sample", [old.get("demo"), *demo_files])
    review_files = [p for p in sorted(files) if re.search(
        r"(?:^|/)(?:[^/]*(?<!p)review[^/]*|审查[^/]*|评审[^/]*)\.(?:md|json|txt)$", p, re.I)]
    link("review", "review reviews review_path review_report independent_review", review_files)
    evidence_files = [p for p in sorted(files) if re.search(
        r"(?:^|/)(?:validation|results|experiment|实验结果|验收)[^/]*\.(?:md|json|csv|txt)$", p, re.I)]
    link("evidence", "evidence result results validation", evidence_files)
    return record


def href(path):
    if urlsplit(path).scheme:
        return quote(path, safe=":/?#[]@!$&'*+,;=%~_-")
    return "../../" + quote(path, safe="/~_-")


def label(text):
    return re.sub(r"([\\*_`\[\]|])", r"\\\1", escape(" ".join(str(text).split())))


def gallery(records):
    groups = defaultdict(list)
    for record in records:
        group = "本批 · " + BATCH if record["batch"] == BATCH else record["category"]
        groups[group].append(record)
    lines = ["# 项目浏览 · c7a91 批次备用入口", "",
             f"共收录 {len(records)} 个目录，其中 {sum(r['batch'] == BATCH for r in records)} 个属于本批。"
             "阅读每项的使用说明可找到启动命令或离线打开方式。历史收录表示项目已存在于所选交付树中。",
             "", "[项目索引和内容版本](index.json) · [生成说明](BUILD.md)", ""]
    for group in sorted(groups, key=lambda g: (not g.startswith("本批 · "), g)):
        lines.extend([f"## {label(group)}（{len(groups[group])}）", ""])
        def order(row):
            return first_text(row.get("manifest", {}), "slot"), row["directory"]

        for r in sorted(groups[group], key=order):
            links = r["links"]
            title = label(r["title"])
            lines.extend([f"**[{title}]({href(r['directory'] + '/')})** · {label(r['status'])}", "",
                          label(r["summary"]), ""])
            extras = []
            for k, name in [("guide", "使用说明"), ("run", "运行文件"), ("demo", "演示"),
                            ("evidence", "验证"), ("review", "审查")]:
                if k in links:
                    extras.append(f"[{name}]({href(links[k])})")
            extras.append(f"[源码]({href(r['directory'] + '/')})")
            if "manifest" in r:
                extras.append(f"[元数据]({href(r['directory'] + '/project.json')})")
            lines.extend([" · ".join(extras), ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD", help="commit or integration branch, default HEAD")
    parser.add_argument("--check", action="store_true", help="report differences without writing")
    args = parser.parse_args()
    revision = git("rev-parse", "--verify", "--end-of-options", args.ref + "^{tree}").decode().strip()
    cache = json.loads((OUT / "historical.json").read_text(encoding="utf-8"))
    folders, blobs = tree(revision, cache)
    records = [project(d, folders[d], blobs[d], cache) for d in sorted(folders)]
    digest = hashlib.sha256(json.dumps(folders, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    outputs = {
        "index.json": json.dumps({"schema": 1, "project_tree_digest_sha256": digest, "projects": records},
                                 ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        "README.md": gallery(records),
    }
    stale = []
    for name, value in outputs.items():
        path = OUT / name
        if args.check:
            if not path.exists() or path.read_bytes() != value.encode():
                stale.append(name)
        else:
            path.write_bytes(value.encode())
    if stale:
        raise SystemExit("Stale catalog: " + ", ".join(stale))
    print(f"{len(records)} project directories; inventory SHA-256 {digest}")


if __name__ == "__main__":
    main()
