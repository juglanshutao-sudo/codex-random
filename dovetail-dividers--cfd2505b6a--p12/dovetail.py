"""Compare tool clearance, then export a matched pair of physical templates."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from geometry import Stock, assess, candidates, layout


def show(rows):
    print("尾数  步距 mm   尾根 mm   内针窄端 mm   最小净宽 mm   结论")
    for r in rows:
        pin = "—" if r['pin_outer'] is None else f"{r['pin_outer']:.3f}"
        passed = "可用" if not r['issues'] else "拒绝 · " + "，".join(r['issues'])
        print(f"{r['count']:>3} {r['pitch']:>9.3f} {r['root_tail']:>9.3f} {pin:>12} {r['minimum']:>12.3f}   {passed}")


def export(job, dest):
    from sheets import export_pages

    dest = dest.absolute()
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise ValueError(f"输出目录已有内容，请指定空目录或新目录：{dest}")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        bundle = Path(tmp)/"bundle"
        bundle.mkdir()
        export_pages(job, bundle)
        (bundle/'layout.json').write_text(json.dumps(job, ensure_ascii=False, indent=2, allow_nan=False)+'\n',encoding='utf-8')
        os.replace(bundle, dest)


def main():
    p = argparse.ArgumentParser(description="直角贯穿燕尾榫：比较凿宽净空，输出成对 A4 实尺纸样。")
    p.add_argument("input",type=Path,help="工件 JSON，见 examples/drawer.json")
    p.add_argument("--tails",type=int,help="选择尾数，并制作 PDF、SVG 与坐标表")
    p.add_argument("--out",type=Path,help="输出到新目录或空目录")
    a = p.parse_args()
    if (a.tails is None) != (a.out is None):
        p.error("--tails 与 --out 需一起使用")
    try:
        stock = Stock.load(json.loads(a.input.read_text(encoding='utf-8')))
        rows = list(candidates(stock))
        show(rows)
        if a.tails is None:
            return 0 if len(rows)>1 else 1
        if not 1 <= a.tails <= 10000:
            raise ValueError("尾数须为 1 至 10000 的整数")
        selected = assess(stock,a.tails)
        if selected["issues"]:
            raise ValueError("所选尾数不可加工："+"，".join(selected["issues"]))
        job = layout(stock, selected)
        export(job, a.out)
        print(f"配对号 {job['id']}  ·  {a.out/'pair.pdf'}  ·  A4 横向，单面，实际大小 100%")
        return 0
    except (ValueError, OSError) as exc:
        print(f"出图失败：{exc}", file=sys.stderr)
        return 2
    except ModuleNotFoundError as exc:
        if exc.name != "reportlab":
            raise
        print("出图需要 ReportLab。请运行 python -m pip install -r requirements.txt",file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
