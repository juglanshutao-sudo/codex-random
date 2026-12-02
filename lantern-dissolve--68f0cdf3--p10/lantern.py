#!/usr/bin/env python3
"""Author, check and render a portable two-projector slideshow."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from rehearsal import audit, describe
from render import bundle
from score import CURVES, ScoreError, check_image, compile_show, defaults, integer, read_show, timestamp, validate


@contextmanager
def new_directory(target):
    if target.exists() or target.is_symlink():
        raise ScoreError(f"目标已存在：{target}。请另选新目录。")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".lantern-", dir=target.parent) as tmp:
        stage = Path(tmp)/"output"
        stage.mkdir()
        yield stage
        stage.rename(target)


def save_json(path, data):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            json.dump(data, tmp, indent=2, ensure_ascii=False)
            tmp.write("\n")
        except BaseException:
            name.unlink(missing_ok=True)
            raise
    try:
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def project(args):
    with new_directory(args.out) as stage:
        (stage/"assets").mkdir()
        show = defaults(args.title)
        for i, image in enumerate(args.images, 1):
            check_image(image)
            name = f"assets/{i:03}{image.suffix.lower()}"
            shutil.copyfile(image, stage/name)
            show["slides"].append({"title":image.stem,"image":name,
                                   "hold_ms":args.hold,"fade_ms":args.fade,"curve":"smooth"})
        validate(show, stage)
        save_json(stage/"show.json", show)
    print(args.out/"show.json")


def size_value(s):
    try:
        width, height = map(int,s.lower().split("x"))
        if min(width,height)<16 or max(width,height)>3840 or width%2 or height%2:
            raise ValueError
        return width,height
    except ValueError:
        raise argparse.ArgumentTypeError("画幅须为 16–3840 之间的偶数，例如 864x540。")


def edit(args, show):
    slides = show["slides"]
    if args.command=="order":
        if sorted(args.sequence) != list(range(1,len(slides)+1)):
            raise ScoreError("顺序必须把当前每个幕号恰好列一次，从 1 开始。")
        show["slides"] = [slides[i-1] for i in args.sequence]
    else:
        selected = slides[integer(args.scene, "幕号", 1, len(slides))-1]
        fields = {"title":args.title,"hold_ms":args.hold,"fade_ms":args.fade,"curve":args.curve}
        if all(val is None for val in fields.values()):
            raise ScoreError("请至少指定一项要修改的参数。")
        selected.update((key,val) for key,val in fields.items() if val is not None)
    validate(show, args.show.parent)
    save_json(args.show, show)
    print(f"已保存 {args.show}；运行 check 检查新的演出时序。")


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command",required=True)
    create = sub.add_parser("new", help="按给定图片顺序创建独立作品目录")
    create.add_argument("out", type=Path)
    create.add_argument("images", type=Path, nargs="+")
    create.add_argument("--title", default="未命名双机演出")
    create.add_argument("--hold", type=int, default=2500)
    create.add_argument("--fade", type=int, default=1200)
    change = sub.add_parser("set", help="修改一幕的标题、驻留、淡变、曲线")
    change.add_argument("show",type=Path)
    change.add_argument("scene",type=int)
    change.add_argument("--title")
    change.add_argument("--hold",type=int)
    change.add_argument("--fade",type=int)
    change.add_argument("--curve",choices=CURVES)
    order = sub.add_parser("order", help="依当前幕号重排作品")
    order.add_argument("show",type=Path)
    order.add_argument("sequence",nargs="+",type=int)
    check = sub.add_parser("check",help="复开清单，检查全部素材、片位与机械窗口")
    check.add_argument("show",type=Path)
    rehearse = sub.add_parser("rehearse", help="将排练实测的走片区间与正式灯谱逐孔核对")
    rehearse.add_argument("show", type=Path)
    rehearse.add_argument("sheet", type=Path)
    rehearse.add_argument("--json", action="store_true", help="打印完整机器可读结果")
    render = sub.add_parser("build",help="导出操作谱、托盘、接触印样与连续 MP4")
    render.add_argument("show",type=Path)
    render.add_argument("out",type=Path)
    render.add_argument("--size", type=size_value, default=(864,540))
    render.add_argument("--fps", type=int,default=24)
    render.add_argument("--sheets-only",action="store_true")
    return p


def main(argv=None):
    args=parser().parse_args(argv)
    try:
        if args.command=="new":
            project(args)
            return 0
        show = read_show(args.show)
        root = args.show.parent
        if args.command in ("set","order"):
            validate(show, root)
            edit(args, show)
            return 0
        perf = compile_show(show,root)
        if args.command=="rehearse":
            result = audit(show, perf, args.sheet)
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else describe(result))
            return 1 if result["conflicting_moves"] else 0
        if args.command=="build":
            integer(args.fps, "fps", 1, 120)
            with new_directory(args.out) as stage:
                bundle(show,root,perf,stage,args.size,args.fps,not args.sheets_only)
        print(f"{show['title']}  ·  {len(show['slides'])} 幕  ·  {timestamp(perf.total_ms)}")
        print("片仓 " + " / ".join(f"{bank} {len(rows)} 张" for bank,rows in perf.trays.items()))
        for w in perf.windows:
            print(f"{w['from']} → {w['to']}  起 {timestamp(w['start_ms'])}  余量 {w['margin_ms']} ms")
        return 0
    except (OSError, ValueError, SyntaxError) as exc:
        print(f"无法完成：{exc}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
