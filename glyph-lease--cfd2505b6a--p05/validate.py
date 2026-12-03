"""Executable acceptance checks, using the CLI as well as the raw interpreter."""
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from machine import replay
from planner import compile_scene, verify


def run(*args, code=0):
    result = subprocess.run([sys.executable, "glyph.py", *args], capture_output=True, text=True)
    assert result.returncode == code, (args, result)
    return (result.stdout or result.stderr).strip()


def check_program(data):
    prog = compile_scene(data)
    snapshots, hazards = replay(prog)
    verify(data, prog, snapshots, hazards)
    for frame, snap in zip(data["frames"], snapshots):
        # Independent oracle: expand each named glyph directly from input cells.
        expected = [tuple(data["glyphs"][name]) if name is not None else (0,)*8
                    for row in frame["cells"] for name in row]
        assert list(snap.pixels) == expected
    return prog


def main():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "stream.json"
        print(run("compile", "examples/ferry.json", "-o", out))
        print(run("verify", "examples/ferry.json", out))
        raw = out.read_bytes()
        assert raw == Path("examples/ferry.ops.json").read_bytes()
        print(run("compile", "examples/overflow.json", "-o", out, code=2))
        assert out.read_bytes() == raw
        stream = json.loads(raw)
        # Inject an illegal overwrite then immediately restore it. Frame snapshots
        # stay correct; the decoder must still detect the transient change.
        boundary = next(i for i, op in enumerate(stream["ops"]) if op[0] == "WAIT")
        old = next(op[2] for op in stream["ops"] if op[:2] == ["LOAD", 0])
        stream["ops"][boundary:boundary] = [["LOAD", 0, [31]*8], ["LOAD", 0, old]]
        out.write_text(json.dumps(stream))
        print(run("verify", "examples/ferry.json", out, code=2))
        export = Path(tmp) / "example.h"
        export.write_text("previous result")
        assert "覆写" in run("arduino", out, "-o", export, code=2)
        assert export.read_text() == "previous result"
        for broken in (["LOAD", 8, old], ["WAIT", True], ["CELL", 2, 0, 32], ["CELL", 0, 0, 0]):
            stream["ops"] = [broken, ["WAIT", 1]]
            try:
                replay(stream)
            except ValueError:
                continue
            raise AssertionError(broken)

    # Use 8, then 2, then 8. The victim never needed again is 7.
    names = [str(i) for i in range(9)]
    bank = {k:[int(k)+1]*8 for k in names}
    def row(keys):
        return {"cells":[keys+[None]*(8-len(keys))],"ms":1}
    scene = dict(width=8,height=1,glyphs=bank,frames=[row(names[:8]),row(["0","8"]),row(names[:7]+["8"])])
    assert check_program(scene)["stats"]["loads"] == 9
    all_blank = dict(width=1,height=1,glyphs={"off":[0]*8},frames=[{"cells":[["off"]],"ms":65535}])
    assert check_program(all_blank)["ops"] == [["WAIT",65535]]
    # Single-controller 20x4 shares CGRAM across all four physical display lines.
    panel = dict(width=20, height=4, glyphs=bank, frames=[
        {"cells":[[names[(c+r)%8] for c in range(20)] for r in range(4)], "ms":300},
        {"cells":[[names[1+(c+r)%8] for c in range(20)] for r in range(4)], "ms":500}])
    assert check_program(panel)["stats"]["guard_blanks"] > 0
    crowded_cells = [r[:] for r in panel["frames"][0]["cells"]]
    crowded_cells[3][19] = "8"
    crowded = dict(width=20, height=4, glyphs=bank, frames=[{"ms":7, "cells":crowded_cells}])
    try:
        compile_scene(crowded)
    except ValueError as exc:
        assert "9 种" in str(exc) and "8@4,20" in str(exc)
    else:
        raise AssertionError("第九种点阵必须报错")
    from PIL import Image
    from preview import export_gif
    long_hold = {"width":1, "height":1, "glyphs":{}, "frames":[{"cells":[[None]],"ms":65535}]*11}
    snaps, hazards = replay(check_program(long_hold))
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp)/"hold.gif"
        export_gif(target,snaps,1,1)
        with Image.open(target) as animation:
            times = []
            for i in range(animation.n_frames):
                animation.seek(i)
                times.append(animation.info["duration"])
            assert len(times)==11 and sum(times)==720890
        # Distinguish an actual final changed frame from a duplicate long hold.
        long_hold["glyphs"] = {"lit":[31]*8}
        long_hold["frames"].append({"cells":[["lit"]], "ms":230})
        mixed, _ = replay(check_program(long_hold))
        export_gif(target,mixed,1,1)
        with Image.open(target) as animation:
            assert animation.n_frames == 12 and "loop" not in animation.info
            animation.seek(10)
            old = animation.convert("RGB").getpixel((10,10))
            animation.seek(11)
            assert animation.info["duration"] == 230
            assert animation.convert("RGB").getpixel((10,10)) != old
        print("长驻留 GIF：11 个稳定画面，共 720890 ms；20×4 跨行字模逐格通过。")
    rng = random.Random(44780)
    bank = {f"p{i}":[i+1]*8 for i in range(14)}
    bank["twin"] = bank["p0"]
    count = 0
    for _ in range(128):
        frames = []
        for _ in range(12):
            names = rng.sample(list(bank), rng.randrange(0,9))+[None]
            cells = [[rng.choice(names) for _ in range(12)] for _ in range(2)]
            frames.append(dict(cells=cells,ms=rng.randint(1,65535)))
        check_program(dict(width=12,height=2,glyphs=bank,frames=frames))
        count += len(frames)
    print(f"定向检查通过。固定种子 44780：128 个随机场景，{count} 帧，{count*24} 个单元逐一还原。")


if __name__ == "__main__":
    main()
