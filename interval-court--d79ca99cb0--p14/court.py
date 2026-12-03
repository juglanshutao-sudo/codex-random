#!/usr/bin/env python3
"""Interval Court command-line interface."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

import allen
import cores
import proofcheck
import proofs


def distinct_keys(pairs):
    doc = {}
    for key, value in pairs:
        if key in doc:
            raise ValueError(f"duplicate JSON key: {key}")
        doc[key] = value
    return doc


def load(path):
    if path == "-":
        source = sys.stdin.read()
    else:
        source = Path(path).read_text(encoding="utf-8")
    return json.loads(source, object_pairs_hook=distinct_keys)


def write_result(path, doc, inputs):
    data = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if path == "-":
        sys.stdout.write(data)
        return
    dest = Path(path)
    for value in inputs:
        if value != "-" and dest.exists() and os.path.samefile(value, dest):
            raise ValueError("output must differ from input files")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest.parent,
                                     delete=False) as output:
        tmp = Path(output.name)
        try:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
            output.close()
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="检验 Allen 真区间时序关系，输出 JSON。")
    subs = ap.add_subparsers(dest="command", required=True)
    for cmd, help_text in (("close", "计算路径一致闭包"), ("solve", "搜索可重放端点模型"),
                           ("verify", "用原始约束检验已保存的模型"),
                           ("prove", "为无解网络生成分情况反证"),
                           ("check-proof", "独立核验反证的分支覆盖和端点矛盾"),
                           ("core", "压缩构成矛盾的原始记录，逐行判断必要性"),
                           ("check-core", "核验矛盾子集和逐行必要性证据")):
        sub = subs.add_parser(cmd, help=help_text)
        sub.add_argument("network", help="网络 JSON 路径，- 表示标准输入")
        sub.add_argument("-o", "--output", default="-", help="原子写入的 JSON 报告路径，默认标准输出")
        if cmd in {"solve", "prove", "core"}:
            sub.add_argument("--budget", type=int, default=10000, help="精确搜索节点数上限（默认 10000）")
        if cmd == "core":
            sub.add_argument("--reduce-budget", type=int, default=10000, help="所有删行试验共用的节点上限")
            sub.add_argument("--proof", help="复用 prove 已生成的无解报告")
        if cmd in {"verify", "check-proof", "check-core"}:
            sub.add_argument("result", help="保存的结果 JSON，- 表示标准输入")
    sub = subs.add_parser("compose", help="组合 A→B 与 B→C 的允许集，报告 A→C")
    sub.add_argument("ab", help="逗号分隔的关系，例如 m,o")
    sub.add_argument("bc", help="逗号分隔的关系，例如 d")
    args = ap.parse_args(argv)
    try:
        if args.command == "compose":
            ab, bc = (allen.label_mask(v.split(",")) for v in (args.ab, args.bc))
            write_result("-", {"allow": allen.names(allen.compose(ab, bc))}, [])
            return 0
        inputs = [args.network]
        if args.command in {"verify", "check-proof", "check-core"}:
            inputs.append(args.result)
        elif args.command == "core" and args.proof:
            inputs.append(args.proof)
        if inputs.count("-") > 1:
            raise ValueError("only one input may use stdin")
        doc = load(args.network)
        if args.command == "verify":
            result = load(args.result)
            if not isinstance(result, dict) or "model" not in result:
                raise ValueError("result requires a model object")
            report = allen.replay(doc, result["model"])
            code = 0 if report["valid"] else 1
        elif args.command in {"check-proof", "check-core"}:
            allen.validate(doc)
            result = load(args.result)
            try:
                if not isinstance(result,dict):
                    raise ValueError("expected a saved JSON report")
                if args.command == "check-core":
                    report = cores.check_core(doc,result.get("core"))
                else:
                    report = proofcheck.check(doc,result.get("certificate"))
                code = 0
            except ValueError as exc:
                report, code = {"valid": False, "error": str(exc)}, 1
        elif args.command == "core":
            certificate = None
            if args.proof:
                previous = load(args.proof)
                if not isinstance(previous,dict) or not isinstance(previous.get("certificate"),dict):
                    raise ValueError("--proof requires a saved certificate")
                certificate = previous["certificate"]
            report = cores.reduce_core(doc, args.budget, args.reduce_budget, certificate)
            code = {"unsat": 1, "unknown": 3}.get(report["status"], 0)
        elif args.command == "prove":
            report = proofs.prove(doc, args.budget)
            code = {"unsat": 1, "unknown": 3}.get(report["status"], 0)
        else:
            report = allen.evaluate(doc, getattr(args, "budget", 0), args.command == "close")
            code = {"unsat": 1, "unknown": 3}.get(report["status"], 0)
        write_result(args.output, report, inputs)
        return code
    except (OSError, ValueError, RecursionError) as exc:
        print(f"interval-court: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
