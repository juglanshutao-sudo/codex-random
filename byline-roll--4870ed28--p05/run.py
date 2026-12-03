#!/usr/bin/env python3
"""Compare author attribution under two independent Git mailmaps."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


class InputError(Exception):
    pass


def git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(LC_ALL="C", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1")
    return env


def git(directory, *args, data=b""):
    result = subprocess.run(["git", "-C", str(directory), *args], input=data,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=git_env())
    if result.returncode:
        raise InputError(result.stderr.decode("utf-8", "replace").strip() or "Git 命令失败")
    return result.stdout


@dataclass
class Bucket:
    count: int = 0
    witness: str = ""

    def add(self, count, witness):
        self.count += count
        if not self.witness or witness < self.witness:
            self.witness = witness


def resolve_revisions(repo, rev):
    """Expand one Git revision expression and peel every endpoint to a pinned commit."""
    if not rev or rev.startswith("-"):
        raise InputError("范围需要提交名或 A..B 形式，例如 HEAD 或 v1..v2")
    terms = git(repo, "rev-parse", "--revs-only", "--end-of-options", rev, "--").splitlines()
    if not terms:
        return []  # For example, all parents of a root commit.

    queries = [term.lstrip(b"^") + b"^{commit}" for term in terms]
    checked = git(repo, "cat-file", "--batch-check=%(objectname) %(objecttype)",
                  data=b"\n".join(queries) + b"\n").splitlines()
    if len(terms) != len(checked):
        raise InputError("Git 返回的范围端点数量不一致")
    resolved = []
    for term, record in zip(terms, checked):
        oid, kind = record.split()
        if kind != b"commit":
            raise InputError(f"修订 {rev!r} 含无法解析为 commit 的端点 {term.decode('ascii')}")
        resolved.append(("^" if term.startswith(b"^") else "") + oid.decode("ascii"))
    return resolved


def read_authors(repo, revisions):
    """Aggregate each author as Git emits commits. Also fingerprint the actual walk."""
    raw = defaultdict(Bucket)
    walk_hash = hashlib.sha256()
    if not revisions:
        return raw, walk_hash.hexdigest()
    command = ["git", "-C", str(repo), "-c", "log.showSignature=false", "log",
               "--no-notes", "--no-color", "--no-decorate", "--no-patch", "--encoding=UTF-8",
               "--format=tformat:%H%x00%an%x00%ae", "--end-of-options", *revisions, "--"]
    # Keep Git errors off the stdout pipe, even if the child emits a large diagnostic.
    with tempfile.TemporaryFile() as errors, subprocess.Popen(
        command, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, stderr=errors, env=git_env()
    ) as child:
        try:
            for line in child.stdout:
                if not line.endswith(b"\n") or line.count(b"\0") != 2:
                    raise InputError("Git 日志中的署名含换行或字段不完整")
                oid, name, email = line[:-1].split(b"\0")
                contact = (name + b" " if name else b"") + b"<" + email + b">"
                if b"\r" in contact:
                    raise InputError(f"署名包含回车，无法将 {oid.decode()} 提交给 Git 映射")
                raw[contact].add(1, oid.decode("ascii"))
                walk_hash.update(oid + b"\n")
            if child.wait():
                errors.seek(0)
                raise InputError(errors.read(8192).decode("utf-8", "replace").strip()
                                 or "Git 日志读取失败")
        finally:
            # A parsing failure can leave the child blocked writing the next record.
            if child.poll() is None:
                child.kill()
    return raw, walk_hash.hexdigest()


def map_authors(directory, contacts, rules):
    (directory / ".mailmap").write_bytes(rules)
    if not contacts:
        return {}
    output = git(directory, "check-mailmap", "--stdin", data=b"\n".join(contacts) + b"\n")
    lines = output.split(b"\n")
    if lines.pop() or len(lines) != len(contacts):
        raise InputError("Git 的映射输出与输入身份数量不符")
    return {raw: identity.decode("utf-8") for raw, identity in zip(contacts, lines)}


def file_bytes(path):
    if not path.is_file():
        raise InputError(f"请提供可读的 mailmap 文件（无规则可用空文件）: {path}")
    return path.read_bytes()


def compare(repo, rev, before_path, after_path):
    before_rules, after_rules = file_bytes(before_path), file_bytes(after_path)
    resolved = resolve_revisions(repo, rev)
    raw, walk_hash = read_authors(repo, resolved)
    with tempfile.TemporaryDirectory(prefix="byline-") as temp:
        isolated = Path(temp)
        git(isolated, "init", "-q", "--template=")
        contacts = sorted(raw)
        old = map_authors(isolated, contacts, before_rules)
        new = map_authors(isolated, contacts, after_rules)

    edges = defaultdict(Bucket)
    old_counts, new_counts = Counter(), Counter()
    destinations, origins = defaultdict(set), defaultdict(set)
    for author, data in raw.items():
        a, b = old[author], new[author]
        edges[a, b].add(data.count, data.witness)
        old_counts[a] += data.count
        new_counts[b] += data.count
        destinations[a].add(b)
        origins[b].add(a)

    return {
        "schema": 1, "revision": rev, "resolved_revisions": resolved,
        "walk_sha256": walk_hash,
        "maps_sha256": {k: hashlib.sha256(v).hexdigest()
                        for k, v in (("before", before_rules), ("after", after_rules))},
        "commits": sum(old_counts.values()), "raw_authors": len(raw),
        "before_authors": len(old_counts), "after_authors": len(new_counts),
        "moved_commits": sum(data.count for (a, b), data in edges.items() if a != b),
        "splits": {a: sorted(bs) for a, bs in sorted(destinations.items()) if len(bs) > 1},
        "merges": {b: sorted(as_) for b, as_ in sorted(origins.items()) if len(as_) > 1},
        "counts": [{"identity": identity, "before": old_counts[identity],
                    "after": new_counts[identity], "net": new_counts[identity] - old_counts[identity]}
                   for identity in sorted(old_counts.keys() | new_counts.keys())],
        "flows": [{"before": a, "after": b, "commits": data.count, "witness": data.witness}
                  for (a, b), data in sorted(edges.items())],
    }


def display(value):
    return json.dumps(value, ensure_ascii=False)[1:-1]


def render(report):
    lines = [f"修订范围  {display(report['revision'])}",
             "固定端点  " + (" ".join(report["resolved_revisions"]) or "空集合"),
             f"提交  {report['commits']}    署名变化  {report['moved_commits']}    "
             f"身份  {report['before_authors']} → {report['after_authors']}",
             f"合并  {len(report['merges'])}    拆分  {len(report['splits'])}"]
    for identity, others in report["merges"].items():
        lines.append("  合并至 " + display(identity) + " ← " + " / ".join(map(display, others)))
    for identity, others in report["splits"].items():
        lines.append("  拆分自 " + display(identity) + " → " + " / ".join(map(display, others)))
    lines.append("\n作者计数（旧 → 新，净变化）")
    for c in report["counts"]:
        lines.append(f"  {c['before']:>4} → {c['after']:<4} ({c['net']:+d})  {display(c['identity'])}")
    lines.append("\n提交流向（每行含一枚完整见证提交）")
    for edge in report["flows"]:
        lines.append(f"  {edge['commits']:>4}  {display(edge['before'])} → {display(edge['after'])}"
                     f"  {edge['witness']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="用两份 mailmap 比较同一 Git 历史的作者署名")
    parser.add_argument("--repo", type=Path, default=Path("."), help="Git 仓库，默认当前目录")
    parser.add_argument("--rev", default="HEAD", help="修订名或范围，例如 v1..v2")
    parser.add_argument("--before", type=Path, required=True, help="旧 mailmap 文件")
    parser.add_argument("--after", type=Path, required=True, help="新 mailmap 文件")
    parser.add_argument("--json", action="store_true", help="输出结构化报告")
    args = parser.parse_args()
    try:
        report = compare(args.repo, args.rev, args.before, args.after)
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report))
        return 0
    except (InputError, OSError, UnicodeError) as exc:
        print(f"byline-roll: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
