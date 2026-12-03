"""Replay a tape offline, show a legal continuation, or export the current prefix."""
import argparse
import json
from pathlib import Path
from game import Invalid, ROOT, load_tape, read_book

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("level", nargs="?", help="曲目编号，省略时列出全部曲目")
    parser.add_argument("moves", nargs="?", default="", help="按次序输入站点字母")
    parser.add_argument("--levels", type=Path, default=ROOT/"levels.json")
    parser.add_argument("--load", type=Path, help="校验并读取存档")
    parser.add_argument("--save", type=Path, help="导出重算通过的存档")
    parser.add_argument("--hint", action="store_true", help="列出仍能通关的下一手")
    args = parser.parse_args()
    try:
        if args.save and args.save.exists() and any(
            source.exists() and args.save.samefile(source)
            for source in (args.levels, ROOT / "levels.json")
        ):
            raise Invalid("存档路径与曲库指向同一文件，请使用单独的存档路径")
        book = read_book(args.levels)
        if args.load:
            if args.level:
                parser.error("--load 与位置参数不可并用")
            if args.load.stat().st_size > 8192:
                raise Invalid("存档超过 8 KiB")
            tape = json.loads(args.load.read_text(encoding="utf8"))
            level, state = load_tape(book,tape)
        else:
            if not args.level:
                for level in book.values():
                    print(level.id,level.row["title"],"目标铃谱",*level.score)
                return
            if args.level not in book:
                raise Invalid("未知曲目")
            level = book[args.level]
            tape = level.pack(list(args.moves.upper()))
            state = level.state(tape["moves"])
        print(level.row["title"],"｜目标铃谱",*level.score)
        for i,t in enumerate(state["turns"],1):
            print(f"{i}  投 {t['site']}  入汇 {t['loss']}  放电 {''.join(t['trace']) or '无'}  稳态",*t["board"])
        print("局面",state["status"],state["reason"],"余币",*state["bag"])
        if level.burn_gate:
            burn = state["burning"]
            trace = " → ".join(["S"]+["、".join(layer) for layer in burn["layers"]])
            print("候选库存", state["goal_match"] or "未匹配", "烧灼", trace, "未烧", "、".join(burn["blocked"]) or "无")
        if args.hint:
            h=level.hint(tape["moves"])
            print("可通关续谱数",h["count"],"下一手","、".join(h["next"]) or "无")
        if args.save:
            args.save.write_text(json.dumps(level.pack(tape["moves"]),indent=2)+"\n",encoding="utf8")
    except (OSError, ValueError) as err:
        parser.exit(2,str(err)+"\n")

if __name__=="__main__":
    main()
