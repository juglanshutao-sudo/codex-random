"""Render the batch report and gallery from committed claims and project manifests."""
import argparse
from collections import defaultdict
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
from urllib.parse import quote

BATCH = "20261201-789b5e3a"
SLOTS = [f"P{n:02}" for n in range(1, 17)]
CATEGORIES = {"A": "视觉与交互", "B": "游戏", "C": "实用软件", "D": "创作工具",
              "E": "AI 工作流", "F": "工程科研", "G": "基础系统"}
ORIGIN = "https://github.com/juglanshutao-sudo/codex-random"
BEGIN = "<!-- BEGIN GENERATED BATCH INDEX -->"
END = "<!-- END GENERATED BATCH INDEX -->"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def commit(repo, ref, required=True):
    result = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", ref + "^{commit}"],
                            capture_output=True, text=True)
    if result.returncode == 0:
        return result.stdout.strip()
    if required:
        raise ValueError(f"缺少 Git 引用 {ref}")
    return None


def trees(repo, revision):
    if not revision:
        return {}
    items = {}
    for record in git(repo, "ls-tree", "-d", "-z", revision).split(b"\0"):
        if record:
            header, path = record.split(b"\t", 1)
            items[path.decode()] = header.decode().split()[-1]
    return items


def esc(value):
    if isinstance(value, (list, tuple)):
        return "、".join(esc(v) for v in value)
    if isinstance(value, dict):
        return "、".join(f"{esc(k)}={esc(v)}" for k, v in value.items())
    return " ".join(str(value or "").split()).replace("|", "\\|").replace("<", "&lt;")


def label(value):
    return esc(value).replace("[", "\\[").replace("]", "\\]")


def resources(item, directory, paths):
    links = []
    for field, title in [("demo", "演示"), ("review", "审查"), ("evidence", "证据")]:
        values = item.get(field)
        if not values:
            continue
        for value in values if isinstance(values, list) else [values]:
            caption = PurePosixPath(value).name if isinstance(values, list) and isinstance(value, str) else title
            if isinstance(value, dict):
                caption = value.get("label") or value.get("title") or title
                value = value.get("path") or value.get("url")
            if not value:
                continue
            if not isinstance(value, str):
                raise ValueError(f"{directory} 的 {field} 需要路径或网址")
            if value.startswith(("https://", "http://")):
                href = quote(value, safe=":/?#%&=@+")
            elif value in {"awaiting_review", "pending", "待审"}:
                continue
            else:
                path, _, anchor = value.partition("#")
                relative = PurePosixPath(path)
                target = (PurePosixPath(directory) / relative).as_posix()
                if relative.is_absolute() or ".." in relative.parts or not (
                    target in paths or any(p.startswith(target + "/") for p in paths)
                ):
                    raise ValueError(f"{directory} 的 {field} 路径未收入指定代码版本 {value}")
                href = "../../../" + quote(target, safe="/")
                if anchor:
                    href += "#" + quote(anchor)
            links.append(f"[{label(caption)}]({href})")
    return " · ".join(links)


def write_block(path, title, lines, check):
    original = path.read_text(encoding="utf-8") if path.exists() else ""
    block = "\n".join([BEGIN, "", *lines, "", END])
    if BEGIN in original or END in original:
        if original.count(BEGIN) != 1 or original.count(END) != 1 or original.index(END) < original.index(BEGIN):
            raise ValueError(f"派生段边界损坏 {path}")
        before, rest = original.split(BEGIN, 1)
        _, after = rest.split(END, 1)
        result = before + block + after
    else:
        result = (original.rstrip() or "# " + title) + "\n\n" + block + "\n"
    if check and result != original:
        raise ValueError(f"需要更新 {path.name}")
    if not check and result != original:
        path.write_text(result, encoding="utf-8")


def main():
    here = Path(__file__).resolve().parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=here.parents[2])
    cli.add_argument("--code-ref", default="HEAD")
    cli.add_argument("--registry-repo", type=Path)
    cli.add_argument("--registry-ref", default="origin/lab/coordination")
    cli.add_argument("--main-ref", default="origin/main")
    cli.add_argument("--branch-ref", default="origin/lab/" + BATCH)
    cli.add_argument("--out", type=Path, default=here)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    registry_repo = args.registry_repo or args.repo
    registration = commit(registry_repo, args.registry_ref)
    source = commit(args.repo, args.code_ref)
    main_revision = commit(args.repo, args.main_ref, required=False)
    branch_revision = commit(args.repo, args.branch_ref, required=False)
    head_trees = trees(args.repo, source)
    main_trees = trees(args.repo, main_revision)
    branch_trees = trees(args.repo, branch_revision)
    paths = set(git(args.repo, "ls-tree", "-rz", "--name-only", source).decode().split("\0"))
    registry = f"registry/{BATCH}"
    # Pin citations to commits that changed this batch, so unrelated pushes leave the pages stable.
    registry_change = git(registry_repo, "log", "-1", "--format=%H", registration, "--", registry).decode().strip()
    claim_files = git(registry_repo, "ls-tree", "--name-only", registration + ":" + registry).decode().splitlines()
    expected = {slot + ".json" for slot in SLOTS}
    if missing := expected.difference(claim_files):
        raise ValueError(f"{registry} 未齐备 {', '.join(sorted(missing))}")

    rows = []
    gallery = defaultdict(list)
    delivered = 0
    for slot in SLOTS:
        claim = json.loads(git(registry_repo, "show", f"{registration}:{registry}/{slot}.json"))
        directory = claim["project_path"]
        if len(PurePosixPath(directory).parts) != 1 or directory in {".", ".."}:
            raise ValueError(f"{slot} 的登记目录无效 {directory}")
        if claim["batch_id"] != BATCH or claim["slot"] != slot:
            raise ValueError(f"{slot} 的登记身份不匹配")
        manifest = directory + "/project.json"
        item = json.loads(git(args.repo, "show", source + ":" + manifest)) if manifest in paths else {}
        if item and (item.get("project_id") != claim["project_id"] or item.get("slot") != slot):
            raise ValueError(f"{manifest} 与登记身份不匹配")
        code = esc(item.get("category") or claim.get("category"))
        title = item.get("title") or item.get("name") or claim.get("title") or claim.get("name") or directory
        name = label(title)
        mechanism = esc(item.get("mechanism") or claim.get("core_mechanism"))
        purpose = esc(item.get("purpose") or claim.get("purpose"))
        status = esc(item.get("status") or claim.get("status") or "未标注")
        owner = esc(item.get("owner") or claim.get("owner"))
        version = esc(item.get("version"))
        run = esc(item.get("run"))
        materials = resources(item, directory, paths)
        saved = "无项目清单"
        on_main = False
        if item:
            relative = "../../../" + quote(directory) + "/"
            name = f"[{name}]({relative})"
            saved = "已提交，远端待核"
            tree = head_trees[directory]
            for name_ref, revision, indexed in [("默认分支", main_revision, main_trees),
                                                 ("批次分支", branch_revision, branch_trees)]:
                if tree == indexed.get(directory):
                    changed = git(args.repo, "log", "-1", "--format=%H", revision, "--", directory).decode().strip()
                    saved = f"[{name_ref}]({ORIGIN}/tree/{changed}/{quote(directory)})"
                    on_main = name_ref == "默认分支"
                    break
            gallery[code].append(f"| {name} | {mechanism} | {purpose} | {status} {version} | {run or '见说明'} | {materials or '—'} |")
        else:
            status = "登记 · " + status
        if on_main and status in {"delivered", "已交付"}:
            delivered += 1
        rows.append(f"| {slot} | {name} | {code} | {mechanism} | {status} | {owner} | {saved} | {materials or '—'} |")

    note = f"已取得项目清单 {sum(map(len, gallery.values()))}/16。清单标记已交付且项目目录与默认分支一致 {delivered}/16。"
    report = [note, "", f"[选题登记快照]({ORIGIN}/tree/{registry_change}/{registry}) · [本批作品与运行方式](gallery.md)",
              "", "| 槽位 | 项目 | 类别 | 核心机制 | 状态 | 负责人 | 保存位置 | 演示与核验 |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |", *rows]
    figures = ["已提交项目的机制、用途与运行方法。[查看全部 16 个槽位及保存状态](report.md)", ""]
    if not gallery:
        figures.append("当前代码版本尚无本批项目清单。")
    for code in sorted(gallery):
        figures.extend([f"## {code} {CATEGORIES.get(code, '')}".rstrip(), "",
                        "| 项目与源码 | 机制 | 用途 | 状态与版本 | 运行 | 演示与核验 |",
                        "| --- | --- | --- | --- | --- | --- |", *gallery[code], ""])
    args.out.mkdir(exist_ok=True, parents=True)
    write_block(args.out / "report.md", "批次交付记录 · " + BATCH, report, args.check)
    write_block(args.out / "gallery.md", "批次作品 · " + BATCH, figures, args.check)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
