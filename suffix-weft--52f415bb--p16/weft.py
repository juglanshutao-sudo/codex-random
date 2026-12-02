"""CLI entry point."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from checker import verify
from formats import check_table, read_json
from solver import BudgetExceeded, solve
from replay import replay


def display(table, proof):
    if proof["verdict"] == "unique":
        states = proof["closed_residuals"]
        return f"唯一可译；闭包含 {len(states)} 个余串。\n{json.dumps(states, ensure_ascii=False)}"
    stream = proof["stream"]
    quote = lambda text: json.dumps(text, ensure_ascii=False)
    lines = [f"最短歧义为 {len(stream)} 个码点。编码串 {quote(stream)}"]
    for i, sequence in enumerate(proof["parses"], 1):
        segments = [table[name] for name in sequence]
        lines.append(f"读法 {i}  {quote(sequence)}")
        lines.append("        " + (" | ".join(map(quote, segments)) if segments else "∅"))
    return "\n".join(lines)


def save_json(path, payload):
    path = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=".weft-", delete=False) as out:
        temporary = out.name
        try:
            json.dump(payload, out, indent=2, ensure_ascii=False)
            out.write("\n")
            out.flush()
        except BaseException:
            os.unlink(temporary)
            raise
    try:
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="异读码簿 · 有限变长码表的唯一可译性与最短反例")
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("analyze", help="分析码表并保存证明")
    audit.add_argument("table")
    audit.add_argument("proof")
    audit.add_argument("--limit", type=int, help="允许的前缀比较次数")
    check = commands.add_parser("verify", help="重新读取并独立校验证明")
    check.add_argument("table")
    check.add_argument("proof")
    explain = commands.add_parser("replay", help="校验已保存的证明并逐步回放分段或闭包")
    explain.add_argument("table")
    explain.add_argument("proof")
    args = parser.parse_args(argv)
    try:
        table = check_table(read_json(args.table))
        if args.command == "analyze":
            dest = Path(args.proof)
            if dest.resolve() == Path(args.table).resolve():
                raise ValueError("码表与证书需要不同路径")
            proof, counts = solve(table, args.limit)
            verify(table, proof)
            save_json(dest, proof)
            print(display(table, proof))
            print(f"已保存 {dest}；比较 {counts['comparisons']} 次。")
        else:
            proof = read_json(args.proof)
            verify(table, proof)
            print("证书通过独立复核。")
            if args.command == "replay":
                for step in replay(table, proof):
                    print(step)
            else:
                print(display(table, proof))
    except BudgetExceeded as error:
        print(error, file=sys.stderr)
        return 3
    except (OSError, ValueError, RecursionError) as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
