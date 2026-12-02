"""Continuous linear-light preview, contact sheet and operator exports."""
import bisect
import csv
import json
import math
from functools import lru_cache
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from rehearsal import FIELDS, worksheet
from score import ScoreError, progress, timestamp


def decode_srgb(v):
    return np.where(v <= 0.04045, v/12.92, ((v+0.055)/1.055)**2.4)


def encode_srgb(v):
    return np.where(v <= 0.0031308, 12.92*v, 1.055*v**(1/2.4)-0.055)


TO_LIGHT = decode_srgb(np.arange(256, dtype=np.float32)/255)
TO_SRGB = np.rint(255*encode_srgb(np.arange(65536)/65535)).astype(np.uint8)


def fitted(path, size):
    with Image.open(path) as img:
        image = ImageOps.exif_transpose(img).convert("RGBA")
    image.thumbnail(size, Image.Resampling.LANCZOS)
    # thumbnail avoids upscaling; small images should still fill their gate.
    target = ImageOps.contain(image, size, Image.Resampling.LANCZOS)
    gate = Image.new("RGB", size)
    x, y = (size[0]-target.width)//2, (size[1]-target.height)//2
    gate.paste(target, (x,y), target.getchannel("A"))
    return gate


class Screen:
    def __init__(self, show, root, perf, size):
        self.size = size
        self.perf = perf
        self.ends = [s.end for s in perf.segments]
        self.black = np.zeros((size[1], size[0], 3), np.float32)

        @lru_cache(maxsize=2)
        def source(i):
            if i is None:
                return self.black
            path = root / show["slides"][i]["image"]
            return TO_LIGHT[np.asarray(fitted(path, size))]
        self.source = source

    def frame(self, at):
        if at >= self.perf.total_ms or at < 0:
            return Image.new("RGB", self.size)
        seg = self.perf.segments[bisect.bisect_right(self.ends, at)]
        light = self.source(seg.left)
        if seg.left != seg.right:
            u = progress(seg, at)
            light = light*(1-u) + self.source(seg.right)*u
        encoded = TO_SRGB[np.rint(light*65535).astype(np.uint16)]
        return Image.fromarray(encoded)


def export_video(screen, perf, output, fps):
    exe = shutil.which("ffmpeg")
    if not exe:
        raise ScoreError("生成 MP4 需要提供含 libx264 的 ffmpeg。")
    w, h = screen.size
    count = math.ceil(perf.total_ms*fps/1000)
    cmd = [exe, "-nostdin", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264",
           "-threads", "2", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "veryfast",
           "-movflags", "+faststart", str(output)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for n in range(count):
            proc.stdin.write(screen.frame(n*1000/fps).tobytes())
        proc.stdin.close()
        if proc.wait():
            raise ScoreError("ffmpeg 编码失败，请检查输出空间和 libx264。")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    return count


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_scores(show, perf, target):
    notes = [show["title"], f"双机操作谱    全长 {timestamp(perf.total_ms)}",
             "准备    对齐两机光轴与焦点。双灯归零，按装片表预装 A01、B01（如有）。",
             "走片    ADVANCE 与银幕上的驻留同时执行，起时至完成保持该机熄灯。",
             "曲线    linear 匀速；smooth 平滑起落（3u²−2u³）。时长为零表示切换。",""]
    for bank in ("A", "B"):
        rows = perf.trays[bank]
        write_csv(target / f"tray-{bank}.csv", rows, ("slot", "scene", "title", "image"))
        notes.append(f"{bank} 机    {'、'.join(str(r['slot'])+' '+r['title'] for r in rows) or '空仓'}")
    notes.extend(("", "起时         动作       从     至       历时      曲线       指令"))
    for c in perf.cues:
        notes.append(f"{timestamp(c['at_ms'])}   {c['action']:<9} {c['from']:<5}  {c['to']:<5}"
                     f"  {c['duration_ms']:>6} ms  {c['curve']:<8} {c['operator']}")
    notes.extend(("", "机械窗口    起时 → 结束 / 最迟完成 / 剩余时间"))
    for w in perf.windows:
        notes.append(f"{w['from']} → {w['to']}    {timestamp(w['start_ms'])} → {timestamp(w['ready_ms'])}"
                     f" / {timestamp(w['deadline_ms'])} / {w['margin_ms']} ms")
    (target/"operator.txt").write_text("\n".join(notes)+"\n", encoding="utf-8")
    write_csv(target/"cues.csv", perf.cues, perf.cues[0].keys())
    write_csv(target/"windows.csv", perf.windows,
              ("bank","from","to","start_ms","ready_ms","deadline_ms","margin_ms"))


def storyboard(show, root, perf, out):
    width, height, gap = 304, 190, 20
    cols = min(len(show["slides"]), 3)
    rows = math.ceil(len(show["slides"])/cols)
    face = str(Path(__file__).with_name("fonts") / "print-labels.otf")
    body = ImageFont.truetype(face, 17)
    small = ImageFont.truetype(face, 15)
    heading = ImageFont.truetype(face, 22)
    ink, secondary = "#233338", "#435257"
    transitions = [cue for cue in perf.cues if cue["action"] in ("DISSOLVE", "CLOSE")]
    opening = perf.cues[0]
    closing = transitions[-1]
    for firstrow in range(0, rows, 6):
        nrows = min(6, rows-firstrow)
        sheet = Image.new("RGB", (cols*(width+gap)+gap, nrows*(height+66)+126), "#ebe6d6")
        draw = ImageDraw.Draw(sheet)
        draw.text((gap,10), "双机幻灯谱  /  CONTACT PRINT", font=heading, fill=ink)
        opening_label = "由全黑起灯" if opening["duration_ms"] else "由全黑直接亮灯"
        draw.text((gap,48), f"开场  {opening_label}  {opening['duration_ms']} ms", font=body, fill=ink)
        for local in range(nrows*cols):
            i = firstrow*cols+local
            if i >= len(show["slides"]):
                break
            slide, transition = show["slides"][i], transitions[i]
            x = gap+(local%cols)*(width+gap)
            y = 86+(local//cols)*(height+66)
            sheet.paste(fitted(root/slide["image"], (width,height)), (x,y))
            draw.text((x, y+height+1), f"{transition['from']}   驻留  {slide['hold_ms']} ms",
                      font=body, fill=ink)
            if transition["to"] == "BLACK":
                label = "收光至全黑" if transition["duration_ms"] else "切至全黑"
            else:
                verb = "叠化至" if transition["duration_ms"] else "切至"
                label = f"{verb} {transition['to']}"
            draw.text((x, y+height+28), f"{label}   {transition['duration_ms']} ms", font=small, fill=secondary)
        footer = f"末幕收光 {timestamp(closing['at_ms'])}   /   全黑 {timestamp(perf.total_ms)}"
        draw.text((gap,sheet.height-32), footer, font=small, fill=ink)
        name = "contact.jpg" if firstrow == 0 else f"contact-{firstrow//6+1}.jpg"
        sheet.save(out/name, quality=92)


def bundle(show, root, perf, out, size, fps, video):
    write_scores(show, perf, out)
    storyboard(show, root, perf, out)
    write_csv(out/"rehearsal.csv", worksheet(show, perf), FIELDS)
    data = {"title":show["title"], "duration_ms":perf.total_ms, "scenes":len(show["slides"]),
            "advances":len(perf.windows), "projectors":show["projectors"]}
    if video:
        frames = export_video(Screen(show,root,perf,size), perf, out/"projection.mp4", fps)
        data.update(video={"size":size, "fps":fps, "frames":frames})
    (out/"manifest.json").write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
