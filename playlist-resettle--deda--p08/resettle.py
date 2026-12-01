"""Rebuild a local music playlist after moving its library. Python 3.10+."""
import argparse
import hashlib
import json
import os
import posixpath
import re
import sys
import tempfile
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit, unquote

FORMAT = "resettle-1"


def parts(path):
    clean = posixpath.normpath(path.replace("\\", "/"))
    return tuple(unicodedata.normalize("NFC", x).casefold() for x in clean.split("/") if x)


def local_path(line):
    if re.match(r"(?i)^https?://", line):
        return None
    if re.match(r"(?i)^file:", line):
        uri = urlsplit(line)
        if uri.query or uri.fragment:
            raise ValueError("file URI 含未转义的 ? 或 #")
        host = "" if uri.netloc.lower() in ("", "localhost") else "//" + uri.netloc
        return host + unquote(uri.path, errors="strict")
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.\-]*:", line) and not re.match(r"^[A-Za-z]:[/\\]", line):
        raise ValueError(f"不支持的引用类型 {line!r}")
    return line


def fail_scan(exc):
    raise exc


def index(root):
    if not root.is_dir():
        raise ValueError("新库应为可读取的目录")
    by_name = defaultdict(list)
    for parent, dirs, files in os.walk(root, onerror=fail_scan):
        dirs[:] = sorted(d for d in dirs if not (Path(parent) / d).is_symlink())
        for name in sorted(files):
            path = Path(parent) / name
            if path.is_symlink() or not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            if safe_relative(relative):
                by_name[parts(name)[-1]].append(relative)
    return by_name


def match(text, old_root, files):
    wanted = parts(text)
    if not wanted:
        return "missing", []
    base = parts(old_root) if old_root else ()
    expected = None
    if base and wanted[:len(base)] == base:
        expected = wanted[len(base):]
    elif not text.startswith(("/", "\\")) and not re.match("^[a-zA-Z]:", text):
        expected = wanted
    ranking = []
    for file in files.get(wanted[-1], []):
        actual = parts(file)
        depth = 0
        for a, b in zip(reversed(wanted), reversed(actual)):
            if a != b:
                break
            depth += 1
        ranking.append(((actual == expected, depth), file))
    if not ranking:
        return "missing", []
    mapped, depth = best = max(score for score, _ in ranking)
    candidates = sorted(file for score, file in ranking if score == best)
    return ("root-relative" if mapped else f"suffix/{depth}"), candidates


def entries(lines):
    rows = []
    for number, raw in enumerate(lines, 1):
        if raw.startswith("#EXT-X-"):
            raise ValueError("检测到 HLS 流清单，请提供本地音乐歌单")
        if not raw.strip() or raw.startswith("#"):
            continue
        path = local_path(raw)
        rows.append((number, raw, path))
    if not rows:
        raise ValueError("歌单中没有曲目")
    return rows


def analyze(lines, old_root, files):
    rows = []
    for number, _, path in entries(lines):
        reason, matches = ("stream", []) if path is None else match(path, old_root, files)
        rows.append(dict(line=number, reason=reason, candidates=matches))
    return rows


def new_file(path, data):
    # Publish complete contents without replacing another user's existing file.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.link(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def save(plan, path):
    new_file(path, (json.dumps(plan, ensure_ascii=False, indent=2) + "\n").encode())


def read_plan(path):
    data = json.loads(path.read_text(encoding="utf8"))
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError("无法识别的迁移簿")
    lines, rows, choices = data.get("lines"), data.get("rows"), data.get("choices")
    if not (isinstance(data.get("old_root"), str) and isinstance(lines, list)
            and all(isinstance(x, str) and len(x.splitlines()) <= 1 and "\n" not in x
                    and "\r" not in x for x in lines)
            and isinstance(rows, list) and isinstance(choices, dict)):
        raise ValueError("迁移簿缺少有效的原始行、库根、候选或选择记录")
    tracks = entries(lines)
    if len(rows) != len(tracks):
        raise ValueError("迁移簿曲目数量不一致")
    allowed = {}
    for row, (number, _, path) in zip(rows, tracks):
        if (not isinstance(row, dict) or type(row.get("line")) is not int
                or row["line"] != number or not isinstance(row.get("candidates"), list)):
            raise ValueError("迁移簿行号或候选列表无效")
        names = row["candidates"]
        if not all(safe_relative(name) for name in names) or names != sorted(set(names)):
            raise ValueError(f"L{number} 候选路径无效")
        files = defaultdict(list)
        for name in names:
            files[parts(name)[-1]].append(name)
        reason, matches = ("stream", []) if path is None else match(path, data["old_root"], files)
        if row.get("reason") != reason or names != matches:
            raise ValueError(f"L{number} 候选与归因不一致")
        allowed[str(number)] = names
    if any(k not in allowed or v not in allowed[k] for k, v in choices.items()):
        raise ValueError("迁移簿选择记录无效")
    mappings = data.get("mappings", {})
    missing = {str(row["line"]) for row in rows if row["reason"] == "missing"}
    if not isinstance(mappings, dict):
        raise ValueError("人工映射列表无效")
    for key, record in mappings.items():
        if (key not in missing or not isinstance(record, dict)
                or not safe_relative(record.get("target"))
                or not isinstance(record.get("sha256"), str)
                or not re.fullmatch("[0-9a-f]{64}", record["sha256"])
                or not isinstance(record.get("note"), str) or not record["note"].strip()):
            raise ValueError("人工映射记录无效")
    return data


def safe_relative(name):
    return (isinstance(name, str) and bool(name) and not re.match(r"^[A-Za-z]:", name)
            and not any(c in name for c in ("\\", "\x00"))
            and name.splitlines() == [name]
            and all(x not in ("", ".", "..") for x in name.split("/")))


def digest_target(library, relative):
    if not safe_relative(relative):
        raise ValueError("映射目标须为库内相对路径，使用正斜线")
    root = library.resolve(strict=True)
    target = root / relative
    if target.resolve(strict=True) != target or not target.is_file():
        raise ValueError("映射目标须为库内普通文件，不能经过符号链接")
    digest = hashlib.sha256()
    with target.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def show(plan):
    for row in plan["rows"]:
        n = row["line"]
        print(f"L{n} [{row['reason']}] {plan['lines'][n - 1]}")
        record = plan.get("mappings", {}).get(str(n))
        if record:
            print(f"   * 人工映射 {record['target']}  SHA-256 {record['sha256']}")
            print(f"     核对依据 {record['note']}")
        for f in row["candidates"]:
            selected = f == plan["choices"].get(str(n)) or len(row["candidates"]) == 1
            print("   " + ("* " if selected else "? ") + f)


def check(lines, parent, library):
    tracks = []
    for _, raw, path in entries(lines):
        if path is None:
            continue
        if Path(raw).is_absolute() or "\\" in raw or re.match(r"^\w+:", raw):
            raise ValueError(f"非可移植路径 {raw!r}")
        resolved = (parent / raw).resolve(strict=True)
        if not resolved.is_relative_to(library) or not resolved.is_file():
            raise ValueError(f"路径越界或文件消失 {raw!r}")
        tracks.append(resolved)
    return tracks


def export(plan, library, output):
    library = library.resolve(strict=True)
    parent = output.parent.resolve(strict=True)
    if not parent.is_relative_to(library):
        raise ValueError("请将新歌单导出到新库内，以便一起搬动")
    lines = plan["lines"][:]
    rows = analyze(lines, plan["old_root"], index(library))
    if rows != plan["rows"]:
        raise ValueError("候选文件已变化，请重新 scan")
    expected = []
    for row in rows:
        n = row["line"]
        if row["reason"] == "stream":
            continue
        candidates = row["candidates"]
        target = plan["choices"].get(str(n))
        if len(candidates) == 1 and target is None:
            target = candidates[0]
        manual = plan.get("mappings", {}).get(str(n))
        if manual:
            target = manual["target"]
            if digest_target(library, target) != manual["sha256"]:
                raise ValueError(f"L{n} 人工确认后的目标内容已变化，请重新 map")
        elif target not in candidates:
            raise ValueError(f"L{n} 没有已确定的文件；请检查 show 或补全新库")
        expected.append(library / target)
        lines[n - 1] = "./" + os.path.relpath(library / target, parent).replace(os.sep, "/")
    data = ("\n".join(lines) + "\n").encode("utf8")
    if check(data.decode().splitlines(), parent, library) != expected:
        raise ValueError("导出内容重新解析失败")
    new_file(output, data)
    print(f"已导出 {len(rows)} 条；其中 {len(expected)} 条本地引用已验证")


def main():
    parser = argparse.ArgumentParser(description="在搬动后的音乐库中恢复 M3U 路径")
    subs = parser.add_subparsers(dest="action", required=True)
    scan = subs.add_parser("scan", help="预演并保存迁移簿")
    scan.add_argument("playlist", type=Path)
    scan.add_argument("library", type=Path)
    scan.add_argument("plan", type=Path)
    scan.add_argument("--old-root", default="")
    scan.add_argument("--encoding", default="utf-8-sig")
    view = subs.add_parser("show", help="重开迁移簿并显示候选与归因")
    view.add_argument("plan", type=Path)
    choose = subs.add_parser("choose", help="按原始行号指定候选并另存")
    choose.add_argument("plan", type=Path)
    choose.add_argument("line", type=int)
    choose.add_argument("candidate")
    choose.add_argument("save_as", type=Path)
    mapping = subs.add_parser("map", help="为完全改名的 missing 行登记人工映射并另存")
    mapping.add_argument("plan", type=Path)
    mapping.add_argument("line", type=int)
    mapping.add_argument("library", type=Path)
    mapping.add_argument("target", help="相对于库根的现有文件名")
    mapping.add_argument("save_as", type=Path)
    mapping.add_argument("--note", required=True, help="人工核对录音的依据")
    emit = subs.add_parser("export", help="重新检查候选并创建便携歌单")
    emit.add_argument("plan", type=Path)
    emit.add_argument("library", type=Path)
    emit.add_argument("output", type=Path)
    verify = subs.add_parser("verify", help="重开导出歌单，验证所有本地引用")
    verify.add_argument("playlist", type=Path)
    verify.add_argument("library", type=Path)
    args = parser.parse_args()
    if args.action == "scan":
        lines = args.playlist.read_text(encoding=args.encoding).lstrip("\ufeff").splitlines()
        plan = dict(format=FORMAT, old_root=args.old_root, lines=lines,
                    choices={}, rows=analyze(lines, args.old_root, index(args.library)))
        save(plan, args.plan)
        show(plan)
    elif args.action == "verify":
        lines = args.playlist.read_text(encoding="utf-8-sig").splitlines()
        paths = check(lines, args.playlist.resolve().parent, args.library.resolve(strict=True))
        print(f"重开成功，本地引用 {len(paths)} 条")
    else:
        plan = read_plan(args.plan)
        if args.action == "show":
            show(plan)
        elif args.action == "map":
            missing = {row["line"] for row in plan["rows"] if row["reason"] == "missing"}
            if args.line not in missing or not args.note.strip():
                raise ValueError("仅可为 missing 行登记映射，须填写核对依据")
            fingerprint = digest_target(args.library, args.target)
            plan.setdefault("mappings", {})[str(args.line)] = dict(
                target=args.target, sha256=fingerprint, note=args.note.strip())
            save(plan, args.save_as)
            show(plan)
        elif args.action == "choose":
            rows = {row["line"]: row for row in plan["rows"]}
            if args.candidate not in rows.get(args.line, {}).get("candidates", []):
                raise ValueError("行号或候选不在预演结果中")
            plan["choices"][str(args.line)] = args.candidate
            save(plan, args.save_as)
            show(plan)
        else:
            export(plan, args.library, args.output)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, LookupError, TypeError) as error:
        sys.exit(f"错误：{error}")
