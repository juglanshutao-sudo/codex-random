#!/usr/bin/env python3
"""只读核验本批 16 个槽位、目录元数据、README、体验与评审入口、源文件和报告的阶段标签。

从任意目录运行本脚本。--ref 可传 origin/main 或已获取的提交，核对两边的文件集合、
Git blob 和执行权限。范围为本批项目、批次目录及元数据指向的仓库内入口（目录递归）。
文件集合包含未跟踪文件，Git 无法表示的空目录不参与比较。--manifest 向标准输出写
JSON，可重定向到核验范围之外。脚本不联网，不执行 run，不判定项目质量、评审结论或阶段实绩。
"""
import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from collections import defaultdict
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit

BATCH = "20261202-c42c47b00d5e"
BATCH_DIR = Path("_lab/batches") / BATCH
PROJECT_NAME = re.compile(r".+--c42c47--p(\d{2})\Z")
SLOTS = set(range(1, 17))
SOURCE_SUFFIXES = set((
    ".py .pyw .ipynb .js .mjs .cjs .jsx .ts .tsx .html .htm .vue .svelte "
    ".go .rs .c .cc .cpp .cxx .h .hpp .cs .java .kt .swift .rb .r .jl .m .lua "
    ".sh .bash .awk .pl .sql .ex .exs .zig .gd .scad .ino .glsl .frag .vert .wgsl "
    ".pde .v .sv .wat .tex .ly .abc .svg .scd .csd .pd .blend .kra .ora"
).split())


def git(root, *args):
    result = subprocess.run(
        ["git", "--literal-pathspecs", "-C", str(root), *args], capture_output=True,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
    )
    if result.returncode:
        raise ValueError(os.fsdecode(result.stderr).strip() or f"git {args[0]} failed")
    return result.stdout


def nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def entry(root, parent, value, scopes):
    """Resolve a literal path in the same manner as the catalogue's quoted links."""
    if not nonempty_text(value) or PureWindowsPath(value).drive or "\\" in value:
        raise ValueError(f"需要仓库内相对路径，得到 {value!r}")
    if Path(value).is_absolute() or urlsplit(value).scheme:
        raise ValueError(f"需要仓库内相对路径，得到 {value!r}")
    # Resolve through every intermediate link, including links outside the project
    # directory. The ref must contain the link itself as well as its target.
    remaining = list(reversed(Path(value).parts))
    path = parent
    followed = 0
    while remaining:
        part = remaining.pop()
        path = path.parent if part == ".." else path / part
        if not path.is_relative_to(root) or ".git" in path.relative_to(root).parts:
            raise ValueError(f"入口越过仓库内容范围 {value!r}")
        if path.is_symlink():
            target = path.readlink()
            followed += 1
            if target.is_absolute() or followed > 40:
                raise ValueError(f"符号链接无法在仓库中移植或解析 {value!r}")
            scopes.add(path)
            path = path.parent
            remaining.extend(reversed(target.parts))
        elif remaining and not path.is_dir():
            raise ValueError(f"入口包含缺失目录 {value!r}")
    if path == root:
        raise ValueError(f"入口越过仓库内容范围 {value!r}")
    if path.is_file():
        if not path.stat().st_size:
            raise ValueError(f"入口文件为空 {value!r}")
    elif not path.is_dir() or not any(p.is_file() for p in path.rglob("*")):
        raise ValueError(f"入口必须为文件或含文件的目录 {value!r}")
    scopes.add(path)
    return path


def inventory(path):
    if path.is_symlink() or not path.is_dir():
        yield path
        return
    for child in sorted(path.iterdir()):
        yield from inventory(child)


def read_project(root, project, slot, scopes, errors):
    item = {"slot": f"P{slot:02}", "path": project.name}
    try:
        readme = entry(root, project, "README.md", scopes)
        if not readme.is_file() or not readme.read_text(encoding="utf-8").strip():
            raise ValueError("README.md 为空或不是文件")
        meta = entry(root, project, "project.json", scopes)
        data = json.loads(meta.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("project.json 应为 JSON 对象")
    except (OSError, ValueError, RuntimeError) as exc:
        errors.append(f"{project.name}: {exc}")
        return item
    for field in ("project_id", "batch_id", "title", "category", "core_mechanism", "version", "status"):
        if not nonempty_text(data.get(field)):
            errors.append(f"{project.name}: {field} 需要非空字符串")
        else:
            item[field] = data[field]
    if data.get("batch_id") != BATCH:
        errors.append(f"{project.name}: batch_id 不匹配")
    if data.get("project_id") != f"{BATCH}-{item['slot']}":
        errors.append(f"{project.name}: project_id 与本批分配的 {item['slot']} 不匹配")
    if "slot" in data and data["slot"] != item["slot"]:
        errors.append(f"{project.name}: slot 与目录不匹配")
    if data.get("category") not in list("ABCDEFG"):
        errors.append(f"{project.name}: category 应为 A 至 G")
    run = data.get("run")
    if not nonempty_text(run) and not (isinstance(run, list) and run and all(map(nonempty_text, run))):
        errors.append(f"{project.name}: run 需要命令文本或非空命令列表")
    item["run"] = run
    for field in ("demo", "review"):
        try:
            entry(root, project, data.get(field), scopes)
            item[field] = data[field]
        except (OSError, ValueError, RuntimeError) as exc:
            errors.append(f"{project.name}: {field}: {exc}")
    item["sources"] = [
        p.relative_to(project).as_posix() for p in inventory(project)
        if p.suffix.lower() in SOURCE_SUFFIXES and not p.is_symlink()
        and p.is_file() and p.stat().st_size
    ]
    if not item["sources"]:
        errors.append(f"{project.name}: 未找到可识别的非空实现或创作源文件")
    return item


def file_info(path, algorithm):
    mode = path.lstat().st_mode
    raw = hashlib.sha256()
    blob = hashlib.new(algorithm) if algorithm else None
    if stat.S_ISLNK(mode):
        content = os.fsencode(os.readlink(path))
        raw.update(content)
        if blob:
            blob.update(f"blob {len(content)}\0".encode() + content)
        git_mode = "120000"
    elif stat.S_ISREG(mode):
        with path.open("rb") as stream:
            if blob:
                blob.update(f"blob {os.fstat(stream.fileno()).st_size}\0".encode())
            while chunk := stream.read(1024 * 1024):
                raw.update(chunk)
                if blob:
                    blob.update(chunk)
        git_mode = "100755" if mode & stat.S_IXUSR else "100644"
    else:
        raise ValueError(f"Git 无法表示此文件类型 {path}")
    info = {"mode": git_mode, "sha256": raw.hexdigest()}
    if blob:
        info["git_blob"] = blob.hexdigest()
    return info


def compare_tree(root, commit, scopes, files, errors):
    # Include matching ref-only projects, including projects absent locally.
    names = git(root, "ls-tree", "-z", "--name-only", commit).split(b"\0")
    scopes.update(root / os.fsdecode(name) for name in names if PROJECT_NAME.fullmatch(os.fsdecode(name)))
    args = sorted(p.relative_to(root).as_posix() for p in scopes)
    tree = git(root, "ls-tree", "-rz", "--full-tree", commit, "--", *args)
    remote = {}
    for record in tree.split(b"\0"):
        if record:
            header, name = record.split(b"\t", 1)
            mode, _, oid = header.decode("ascii").split()
            remote[os.fsdecode(name)] = (mode, oid)
    for path in sorted(files.keys() | remote.keys()):
        if path not in files:
            errors.append(f"仅 Git 树存在: {path}")
        elif path not in remote:
            errors.append(f"仅本地存在: {path}")
        elif remote[path] != (files[path]["mode"], files[path]["git_blob"]):
            errors.append(f"Git blob 或模式不一致: {path}")


def check(args):
    root = args.root.resolve(strict=True)
    batch_dir = root / BATCH_DIR
    if not batch_dir.is_dir() or batch_dir.resolve() != batch_dir:
        raise ValueError(f"找不到常规批次目录 {batch_dir}")
    errors, projects = [], []
    scopes = {batch_dir}
    slots = defaultdict(list)
    for directory in sorted(root.glob("*--c42c47--p*")):
        match = PROJECT_NAME.fullmatch(directory.name)
        if not match or int(match[1]) not in SLOTS or directory.is_symlink() or not directory.is_dir():
            errors.append(f"非法批次项目目录: {directory.name}")
            continue
        slot = int(match[1])
        slots[slot].append(directory.name)
        scopes.add(directory)
        projects.append(read_project(root, directory, slot, scopes, errors))
    for slot in sorted(SLOTS):
        if len(slots[slot]) != 1:
            errors.append(f"P{slot:02}: 预期一个项目，找到 {len(slots[slot])}")
    for field in ("project_id", "title", "core_mechanism"):
        seen = {}
        for project in projects:
            if field in project:
                value = " ".join(project[field].split()).casefold()
                if value in seen:
                    errors.append(f"{field} 重复: {seen[value]}, {project['path']}")
                seen[value] = project["path"]
    try:
        report = entry(root, batch_dir, "report.md", scopes).read_text(encoding="utf-8")
        for stage in ("V0", "V1", "V2", "V3"):
            if not re.search(rf"(?<![A-Za-z0-9]){stage}(?![0-9])", report, re.I):
                errors.append(f"report.md 缺少阶段 {stage}")
    except (OSError, ValueError, RuntimeError) as exc:
        errors.append(f"report.md: {exc}")

    commit = algorithm = None
    if args.ref:
        commit = git(root, "rev-parse", "--verify", "--end-of-options", args.ref + "^{commit}").decode().strip()
        algorithm = git(root, "rev-parse", "--show-object-format=storage").decode().strip()
    paths = {p for scope in scopes for p in inventory(scope)}
    files = {p.relative_to(root).as_posix(): file_info(p, algorithm) for p in sorted(paths)}
    if commit:
        compare_tree(root, commit, scopes, files, errors)
    return {"batch_id": BATCH, "valid": not errors, "ref": args.ref, "commit": commit,
            "projects": sorted(projects, key=lambda item: item["slot"]),
            "files": files, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3],
                        help="核验的仓库根目录，默认从本脚本位置推导")
    parser.add_argument("--ref", help="已在本地获取的远端引用或确定提交")
    parser.add_argument("--manifest", action="store_true", help="以 JSON 输出核验结果和文件清单")
    args = parser.parse_args()
    try:
        result = check(args)
    except (OSError, ValueError, RuntimeError) as exc:
        result = {"batch_id": BATCH, "valid": False, "errors": [str(exc)]}
    if args.manifest:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif result["valid"]:
        print(f"{BATCH}: 16 个槽位，{len(result['files'])} 个文件，结构核验通过")
        if result["commit"]:
            print(f"文件集合、Git blob 和权限与 {result['commit']} 一致")
    else:
        for error in result["errors"]:
            print(error, file=sys.stderr)
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
