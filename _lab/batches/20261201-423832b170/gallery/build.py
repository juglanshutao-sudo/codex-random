"""Compile the batch catalogue from the project's canonical local records."""
from __future__ import annotations

import argparse
import array
import json
import os
import shlex
import sys
import wave
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BATCH = HERE.parent.name
CATEGORIES = {
    "A": "视觉与交互作品", "B": "完整游戏", "C": "实用独立软件",
    "D": "创作工具", "E": "AI 工作流应用", "F": "工程与科研", "G": "基础系统",
}
# Editorial Chinese search titles. Official English titles and facts come from project.json.
TITLES = {
    "P01": "观测窗中的事件间隔", "P02": "体素弦长", "P03": "租买期限",
    "P04": "新类别观测站", "P05": "资源分叉地图", "P06": "时区转换透镜",
    "P07": "期刊交叉引用", "P08": "稀疏镜像地图", "P09": "双曲镜盘",
    "P10": "末灯舞台", "P11": "归仓播种", "P12": "组合子灯笼",
    "P13": "沙堆与生成树", "P14": "逆行卡农", "P15": "时间切片图鉴",
    "P16": "孤岛残局",
}
ENGINES = {"P06":"lens.py", "P09":"geometry.js", "P10":"engine.js", "P11":"engine.js",
           "P14":"room_score.py", "P16":"src/engine.js"}
# A catalogue plate points at a real artifact in its original directory.
PLATES = {
    "P09": ("demo/indigo-shoal.svg", "靛蓝鱼群 · 双曲反射图"),
    "P10": ("evidence/v3-desktop.png", "第一幕 · 舞台灯阵"),
    "P11": ("evidence/v3-turn-token.png", "第九关 · 逆向播种"),
    "P15": ("evidence/veil/plate.png", "Veil · 时间切片合成图"),
}


def excerpt(path):
    if path.suffix.lower() not in {".json", ".xml", ".txt", ".tsv", ".csv", ".canon"}:
        return ""
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        lines = json.dumps(data, indent=2, ensure_ascii=False).splitlines()
    else:
        with path.open(encoding="utf-8") as reader:
            lines = [line.rstrip() for _, line in zip(range(16), reader)]
    return "\n".join(line[:160] for line in lines[:12]).strip()


def soundtrack(path):
    with wave.open(str(path), "rb") as wav:
        if wav.getsampwidth() != 2:
            raise ValueError(f"Unsupported preview sample width in {path.name}")
        channels = wav.getnchannels()
        frames = wav.getnframes()
        samples = array.array("h", wav.readframes(frames))
        if sys.byteorder == "big":
            samples.byteswap()
        peaks = []
        for i in range(100):
            window = samples[(frames*i//100)*channels:(frames*(i+1)//100)*channels]
            peaks.append(round(max(map(abs,window), default=0) / 32768, 4))
        return {"seconds": round(frames/wav.getframerate(), 2), "peaks": peaks}


def collect():
    rows = []
    for path in sorted(ROOT.glob("*--423832--p[0-9][0-9]/project.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        slot = record["slot"]
        if record["batch_id"] != BATCH or record["project_path"] != path.parent.name:
            raise ValueError(f"Metadata/directory mismatch at {path}")
        if slot not in TITLES or not path.parent.name.endswith(slot.lower()):
            raise ValueError(f"Invalid project slot {slot}")

        def asset(name):
            target = (path.parent / name).resolve()
            if not target.is_relative_to(path.parent) or not target.is_file():
                raise ValueError(f"Missing project asset {slot} {name}")
            return quote(os.path.relpath(target, HERE), safe="/-._~")

        if record.get("review"):
            review = asset(record["review"])
        else:
            reports = [ROOT/r["path"] for r in record.get("independent_reviews", [])]
            report = next((p for p in reversed(reports) if p.resolve().is_relative_to(HERE.parent/"reviews") and p.is_file()), None)
            if not report:
                raise ValueError(f"No review artifact for {slot}")
            review = quote(os.path.relpath(report,HERE), safe="/-._~")
        demo_name = record["demo"]
        demo = asset(demo_name)
        code = ENGINES.get(slot) or next(
            (word for word in shlex.split(record["run"]) if word.endswith(".py")), None)
        if not code:
            raise ValueError(f"No source entry for {slot}")
        row = {
            "slot": slot, "title": record["title"], "name": TITLES[slot],
            "category": CATEGORIES[record["category"]], "purpose": record["purpose"],
            "mechanism": record["core_mechanism"], "io": record["inputs_outputs"],
            "run": record["run"], "demo": demo, "demoName": demo_name,
            "readme": asset("README.md"), "review": review, "source": asset(code),
            "directory": path.parent.name,
        }
        plate = PLATES.get(slot)
        if slot == "P16":
            candidates = sorted(path.parent.glob("evidence/*desktop*.png"))
            if candidates:
                plate = (str(candidates[-1].relative_to(path.parent)), "实机画面 · 岛屿棋局")
        if plate:
            row.update(kind="image", media=asset(plate[0]), caption=plate[1])
        elif Path(demo_name).suffix.lower() in {".png", ".svg", ".jpg", ".webp"}:
            row.update(kind="image", media=demo, caption=Path(demo_name).name)
        elif slot == "P14":
            row.update(kind="audio", media=asset("demo/mix.wav"), caption="Threading Water · 三声部混音",
                       audio=soundtrack(path.parent/"demo/mix.wav"))
        else:
            preview = excerpt(path.parent/demo_name)
            if not preview:
                raise ValueError(f"No readable data preview for {slot}: {demo_name}")
            row.update(kind="text", sample=preview, caption=demo_name)
        rows.append(row)
    rows.sort(key=lambda r:r["slot"])
    if not rows or len({r["slot"] for r in rows}) != len(rows):
        raise ValueError("No project metadata or duplicate project slot")
    return rows


def render(rows):
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return ((HERE/"template.html").read_text(encoding="utf-8").replace("%%DATA%%",data)
            .replace("%%STYLES%%",(HERE/"style.css").read_text(encoding="utf-8"))
            .replace("%%APP%%",(HERE/"gallery.js").read_text(encoding="utf-8")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--complete", action="store_true", help="require all sixteen slots")
    parser.add_argument("--check", action="store_true", help="check index.html without writing")
    args = parser.parse_args()
    rows = collect()
    missing = sorted(TITLES.keys()-{r["slot"] for r in rows})
    if args.complete and missing:
        parser.error("Missing metadata: "+", ".join(missing))
    output = render(rows)
    target = HERE/"index.html"
    if args.check:
        if not target.is_file() or target.read_text(encoding="utf-8") != output:
            sys.exit("index.html differs from canonical metadata or sources")
    else:
        target.write_text(output, encoding="utf-8")
    print(f"{len(rows)} records / {len({r['category'] for r in rows})} categories; missing: {', '.join(missing) or 'none'}")
