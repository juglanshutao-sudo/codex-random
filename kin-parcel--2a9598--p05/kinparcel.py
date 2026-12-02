#!/usr/bin/env python3
"""Local GEDCOM subtree exporter. Run python3 kinparcel.py -h."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

from gedkin import ParcelError, json_bytes, model, parse, render, verify


def cli():
    p = argparse.ArgumentParser(description="家谱分送本 · 导出可重开的 GEDCOM 7.0 子树")
    sub = p.add_subparsers(dest="cmd", required=True)
    listing = sub.add_parser("list", help="本地列出源家谱的人物及标识")
    listing.add_argument("source", type=Path)
    for cmd, description in [("preview", "本地检查选中人物与代数"), ("export", "写入分享件和独立审计")]:
        select = sub.add_parser(cmd, help=description)
        select.add_argument("source", type=Path)
        select.add_argument("--seed", action="append", required=True, help="种子人物，如 @TIDE@，可重复")
        select.add_argument("--generations", type=int, required=True, help="沿指定方向的最大亲子步数")
        select.add_argument("--direction", choices=["ancestors", "descendants"], required=True)
        select.add_argument("--private", action="append", default=[], help="排除并阻断的人员标识，可重复")
        if cmd == "export":
            select.add_argument("--out", type=Path, required=True, help="给亲属的 .ged 文件")
            select.add_argument("--audit", type=Path, required=True, help="在分享目录之外保存的私有 .json")
    check = sub.add_parser("verify", help="重开分享件，检查白名单及所有反向关系")
    check.add_argument("source", type=Path)
    check.add_argument("--audit", type=Path, help="另校验字节哈希是否与私有审计匹配")
    return p


def check_existing(path, data, private=False):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(mode):
        raise ParcelError(f"目标必须是普通文件：{path}")
    if private and mode & 0o077:
        raise ParcelError(f"审计权限过宽，请检查并执行 chmod 600：{path}")
    if path.read_bytes() != data:
        raise ParcelError(f"目标已存在且内容不同，保留原文件。请选择另一文件名：{path}")
    return True


def publish(path, data, private=False):
    """The link operation exposes only a fully written file and never replaces one."""
    if check_existing(path, data, private):
        return
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".kinparcel-", delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            try:
                os.link(temp, path)
            except FileExistsError:
                check_existing(path, data, private)
        finally:
            temp.unlink(missing_ok=True)
    descriptor = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def save_pair(source, out, audit, public_data, ledger_data):
    if out.suffix.lower() != ".ged" or audit.suffix.lower() != ".json":
        raise ParcelError("分享件使用 .ged，私有审计使用 .json")
    # Resolve ancestor symlinks before testing separation; reject leaf symlinks.
    if out.is_symlink() or audit.is_symlink():
        raise ParcelError("输出文件不能是符号链接")
    source, out, audit = (p.resolve() for p in (source, out, audit))
    if source.is_relative_to(out.parent) or audit.is_relative_to(out.parent) or audit == source:
        raise ParcelError("请用独立目录存放分享件；原件和审计均须位于此目录之外")
    check_existing(out, public_data)
    check_existing(audit, ledger_data, private=True)
    publish(audit, ledger_data, private=True)
    publish(out, public_data)


def run(args):
    data = args.source.read_bytes()
    if args.cmd == "verify":
        result = verify(data)
        if args.audit:
            try:
                ledger = json.loads(args.audit.read_bytes())
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise ParcelError("审计 JSON 无效") from exc
            if not isinstance(ledger, dict) or ledger.get("parcel_sha256") != result["sha256"]:
                raise ParcelError("分享件 SHA-256 与审计不符")
            result["audit_digest_matches"] = True
        return result
    tree = model(parse(data))
    if args.cmd == "list":
        return [{"id": p, "name": name, "restricted": p in tree.restricted_people} for p, name in tree.people.items()]
    public, ledger = render(tree, args.seed, args.private, args.direction, args.generations, hashlib.sha256(data).hexdigest())
    summary = verify(public)
    if args.cmd == "preview":
        return {"reopen": summary, "selected": [dict(v, name=tree.people[v["original"]]) for v in ledger["included"]],
                "explicit_private": ledger["explicit_private"], "record_restrictions": ledger["record_restrictions"],
                "omitted": ledger["omitted"]}
    save_pair(args.source, args.out, args.audit, public, json_bytes(ledger))
    return {"share": str(args.out), "private_audit": str(args.audit), "reopen": verify(args.out.read_bytes())}


def main():
    args = cli().parse_args()
    try:
        result = run(args)
        sys.stdout.buffer.write(json_bytes(result))
    except (ParcelError, OSError) as exc:
        print(f"未完成：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
