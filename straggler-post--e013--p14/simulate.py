"""Command-line scenario player."""
import argparse
from collections import Counter
import json
from pathlib import Path

from model import Model, ModelError
from warp import Engine


def distinct_keys(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ModelError(f"重复 JSON 键 {key!r}")
        values[key] = value
    return values


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=distinct_keys)


def main():
    parser = argparse.ArgumentParser(description="逆邮时钟 · Time Warp 场景复验")
    parser.add_argument("model")
    parser.add_argument("--schedule", help="JSON 命令列表，其余工作自动排空")
    parser.add_argument("--seed", type=int, help="随机化未指定的投递及 LP 执行顺序")
    parser.add_argument("--cancellation", choices=("messages", "direct"), default="messages",
                        help="messages 显式投递反信，direct 直接撤销仍在队列内的正信")
    parser.add_argument("--limit", type=int, default=100000)
    parser.add_argument("--json", action="store_true", help="输出完整两套事件日志、轨迹和核对结果")
    args = parser.parse_args()
    try:
        model = Model(read(args.model))
        result = Engine(model, args.cancellation).finish(read(args.schedule) if args.schedule else [], args.seed, args.limit)
    except (ValueError, OSError) as e:
        parser.exit(2, f"输入或调度错误：{e}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for row in result["trace"]:
            action = row["action"]
            if action in ("execute", "undo", "send-", "annihilate", "hold-", "direct-cancel"):
                detail = ""
                if action == "execute":
                    detail = f'{row["before"]} → {row["after"]}'
                elif action == "undo":
                    detail = f'恢复 {row["restored"]}'
                elif action in ("annihilate", "direct-cancel"):
                    detail = row["location"]
                print(f'{row["step"]:>3}  {action:<10} t={row["t"]:<3} {row["lp"]:<8} {row["id"]}#{row["token"]}  {detail}')
            if action == "gvt":
                bound = row["bound"] if row["bound"] is not None else "∞"
                print(f'{row["step"]:>3}  GVT {bound}  本轮提交 {row["committed"]}  待回收历史 {row["history_left"]}')
        count = Counter(row["action"] for row in result["trace"])
        actual = result["optimistic"]
        print(f'终态 {actual["state"]}，提交 {len(actual["events"])}，撤回执行 {count["undo"]}，发出反信 {count["send-"]}')
        print("串行终态与提交日志逐项一致" if result["match"] else "核对失败")
    return 0 if result["match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
