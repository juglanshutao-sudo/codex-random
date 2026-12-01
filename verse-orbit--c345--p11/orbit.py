"""从一个汉字词环印出可往返阅读的诗版。"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
from cycle import solve
from press import render

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vocab", type=Path, default=ROOT/"vocabulary.json", help="原创三字句 JSON 词表")
    parser.add_argument("--seed", type=int, default=14, help="0 至 999999，默认 14")
    parser.add_argument("--length", type=int, default=7, help="三至八句，默认七句")
    parser.add_argument("--anchor", default="潮", help="第一字")
    parser.add_argument("--require", default="", help="环中必须出现的汉字，如 舟月")
    parser.add_argument("--font", help="字模缺字时补用的本地 OTF、TTF 或 TTC")
    parser.add_argument("--index", type=int, default=2, help="字体集合序号，单字体用零")
    parser.add_argument("--out", type=Path, default=Path("edition.svg"), help="输出 SVG 文件")
    parser.add_argument("--reprint", type=Path, help="从现有 SVG 内嵌词表和约束复印")
    args = parser.parse_args()
    try:
        if args.reprint:
            if args.out.resolve() == args.reprint.resolve():
                raise ValueError("复印件须与原稿分开保存。")
            node = ET.parse(args.reprint).find(".//{http://www.w3.org/2000/svg}metadata[@id='edition']")
            if node is None or not node.text:
                raise ValueError("找不到此作品的内嵌版样。")
            saved = json.loads(node.text)
            if not isinstance(saved, dict) or saved.get("format") != "verse-orbit/1":
                raise ValueError("版样格式不可识别。")
            work = solve(saved["vocabulary"], saved["seed"], saved["length"],
                         saved["anchor"], saved["required"])
            if work != saved:
                raise ValueError("内嵌词表与实际记录的诗环不一致。")
        else:
            vocab = json.loads(args.vocab.read_text(encoding="utf-8"))
            work = solve(vocab, args.seed, args.length, args.anchor, args.require)
        svg = render(work, args.font, args.index)
        if args.out.suffix.lower() != ".svg":
            raise ValueError("输出文件请使用 .svg 扩展名。")
        if args.out.resolve() == args.vocab.resolve():
            raise ValueError("请选择与输入词表不同的输出路径。")
        with tempfile.NamedTemporaryFile(dir=args.out.parent, delete=False) as temp:
            temp_path = Path(temp.name)
        try:
            temp_path.write_bytes(svg)
            os.replace(temp_path, args.out)
        finally:
            temp_path.unlink(missing_ok=True)
    except (OSError, ValueError, IndexError, KeyError, TypeError, ET.ParseError) as exc:
        parser.exit(2, f"无法排印：{exc}\n")
    print("顺读　" + "，".join(work["forward"]) + "。")
    print("逆读　" + "，".join(work["return"]) + "。")
    print(f"诗版　{args.out}")

if __name__ == "__main__":
    main()
