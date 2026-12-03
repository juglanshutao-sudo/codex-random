#!/usr/bin/env python3
"""第九个字模 · HD44780 动画编译与重放"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from arduino_export import header
from machine import replay
from planner import compile_scene, verify
from preview import export_gif, terminal


def load(path):
    def unique(pairs):
        data = {}
        for key, value in pairs:
            if key in data:
                raise ValueError(f"重复字段 {key!r}")
            data[key] = value
        return data
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)
    except ValueError as exc:
        raise ValueError(f"{path}：{exc}") from exc


def save(path, writer):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        writer(temp)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def different(output, inputs):
    if any(output.resolve() == path.resolve() for path in inputs):
        raise ValueError("输出路径与输入相同")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    compile_cmd = commands.add_parser("compile", help="编译 JSON 场景并自检")
    compile_cmd.add_argument("scene", type=Path)
    compile_cmd.add_argument("-o", "--output", required=True, type=Path)
    play = commands.add_parser("replay", help="从指令流生成终端点阵与动图")
    play.add_argument("program", type=Path)
    play.add_argument("--frame", type=int, help="仅在终端显示指定帧（从 1 起）")
    play.add_argument("--gif", type=Path, help="另存完整单次播放 GIF，需要 Pillow")
    check = commands.add_parser("verify", help="对照源帧逐格核对指令流")
    check.add_argument("scene", type=Path)
    check.add_argument("program", type=Path)
    export = commands.add_parser("arduino", help="从已编译指令流导出 LiquidCrystal C++ 播放头文件")
    export.add_argument("program", type=Path)
    export.add_argument("-o", "--output", required=True, type=Path)
    export.add_argument("--name", default="animation", help="导出命名空间 glyph_ 后面的名称")
    args = parser.parse_args()
    try:
        if args.action == "compile":
            different(args.output, [args.scene])
            scene = load(args.scene)
            stream = compile_scene(scene)
            frames, hazards = replay(stream)
            verify(scene, stream, frames, hazards)
            save(args.output, lambda p: p.write_text(json.dumps(stream, ensure_ascii=False,
                 separators=(",", ":"))+"\n", encoding="utf-8"))
            s = stream["stats"]
            print(f"{len(frames)} 帧通过逐格重放。LOAD {s['loads']}，逐帧重载 {s['frame_reload_loads']}，"
                  f"驻留命中 {s['resident_hits']}，CELL {s['cell_writes']}（其中撤回旧引用 {s['guard_blanks']}）。")
        else:
            stream = load(args.program)
            frames, hazards = replay(stream)
            w, h = stream["width"], stream["height"]
            if args.action == "arduino":
                different(args.output, [args.program])
                if hazards:
                    raise ValueError(f"指令流覆写仍在显示的字模，无法导出：{hazards[0]}")
                code = header(stream, args.name)
                save(args.output, lambda p: p.write_text(code, encoding="utf-8"))
                print(f"{args.output}  ·  glyph_{args.name}::play(lcd)  ·  {w}×{h} / {len(frames)} 帧")
            elif args.action == "verify":
                verify(load(args.scene), stream, frames, hazards)
                print(f"通过：{len(frames)} 帧 / {len(frames)*w*h} 格 / {sum(s.ms for s in frames)} ms，零可见槽覆写。")
            else:
                if args.frame is not None and not 1 <= args.frame <= len(frames):
                    raise ValueError(f"--frame 可选 1–{len(frames)}")
                if args.gif:
                    different(args.gif, [args.program])
                    save(args.gif, lambda p: export_gif(p, frames, w, h))
                for n, snap in enumerate(frames, 1):
                    if args.frame is None or n == args.frame:
                        print(f"第 {n}/{len(frames)} 帧   {snap.ms} ms   WAIT @ {snap.end_pc}")
                        print(terminal(snap, w, h))
                        print("码位  " + " / ".join(" ".join("·" if code == 32 else str(code)
                              for code in snap.codes[r*w:(r+1)*w]) for r in range(h)))
                if hazards:
                    print(f"发现 {len(hazards)} 次可见槽覆写。首次 {hazards[0]}", file=sys.stderr)
    except (OSError, ValueError, ImportError) as exc:
        parser.exit(2, f"错误：{exc}\n")


if __name__ == "__main__":
    main()
