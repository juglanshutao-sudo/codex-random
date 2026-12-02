"""Build a versioned gallery of this batch from one immutable delivery tree."""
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


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def tree(revision):
    """All registered c7a91 paths have a unique root-level suffix."""
    folders, blobs = {}, defaultdict(dict)
    paths = registered_paths(revision)
    if not paths:
        return folders, blobs
    records = git("ls-tree", "-rtz", revision, "--", *paths)
    for record in records.split(b"\0"):
        if not record:
            continue
        header, raw = record.split(b"\t", 1)
        _, kind, oid = header.decode().split()
        folder, sep, path = raw.decode().partition("/")
        if not sep and kind == "tree":
            folders[folder] = oid
        elif sep and kind == "blob":
            blobs[folder][path] = oid
    return folders, blobs


def registered_paths(revision):
    paths = git("ls-tree", "--name-only", revision).decode().splitlines()
    return [p for p in paths if re.fullmatch(r".+--c7a91--p(?:0[1-9]|1[0-6])", p)]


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


def project(folder, oid, files):
    readme = next((f for f in files if f.lower() == "readme.md"), "")
    manifest = "project.json" if "project.json" in files else ""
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
    fallback = {}
    if readme and (not title or not summary):
        fallback = readme_excerpt(git("cat-file", "blob", files[readme]).decode("utf8"), folder)
    category = first_text(meta, "category", "categories", "type", "kind", "discipline")
    if not meta and not readme:
        category = "待归类目录"
    status = first_text(meta, "status", "state", "delivery_status", "release_status")
    batch = first_text(meta, "batch_id", "batch")
    if not batch and "--c7a91--" in folder:
        batch = BATCH
    record = {
        "directory": folder, "git_tree": oid, "title": title or fallback.get("title", folder),
        "summary": summary or fallback.get("summary", "") or "详见项目目录。",
        "category": category or "其他",
        "status": status or "状态未声明",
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
        "index.html", "dist/index.html"])
    demo_files = [p for p in sorted(files) if re.search(
        r"(?:^|/)(?:preview|demo|desktop|screenshot|示例)[^/]*\.(?:png|webp|gif|mp4|svg|jpg|html)$", p, re.I)]
    link("demo", "demo preview screenshot screenshots sample", [*demo_files])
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
        group = record["category"]
        groups[group].append(record)
    lines = ["# 自主研发实验室 · 批次 " + BATCH, "",
             f"本索引收录该批次已保存的 {len(records)} 个项目。各条目的版本绑定到项目的 Git 树，"
             "可从使用说明、演示和审查报告进入。", "",
             "[仓库统一目录](../catalog/README.md) · [本批交付报告](../batches/" + BATCH +
             "/report.md) · [机器可读索引](index.json) · [重新生成](BUILD.md)", ""]
    for group in sorted(groups):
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
    folders, blobs = tree(revision)
    records = [project(d, folders[d], blobs[d]) for d in sorted(folders)]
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
