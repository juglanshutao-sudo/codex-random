"""Authoring model and two-projector cue compiler. Time is integer milliseconds."""
from dataclasses import dataclass
from pathlib import Path
import json

from PIL import Image

BANKS = ("A", "B")
CURVES = ("linear", "smooth")
MAX_MS = 86_400_000


class ScoreError(ValueError):
    pass


def integer(value, name, low=0, high=MAX_MS):
    if type(value) is not int or not low <= value <= high:
        raise ScoreError(f"{name} 需要 {low} 至 {high} 范围内的整数。")
    return value


def label(value, name):
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ScoreError(f"{name} 需要非空单行文本。")
    return value


def object_at(value, name):
    if not isinstance(value, dict):
        raise ScoreError(f"{name} 需要 JSON 对象。")
    return value


def defaults(title):
    return {"version": 1, "title": title, "opening_ms": 1000,
            "projectors": {b: {"advance_ms": 1000, "capacity": 80} for b in BANKS},
            "slides": []}


def read_show(path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def check_image(path):
    with Image.open(path) as img:
        if getattr(img, "n_frames", 1) != 1:
            raise ScoreError(f"{path.name} 是多帧素材。请导出单帧图像。")
        img.load()


def validate(show, root, images=True):
    object_at(show, "作品")
    if type(show.get("version")) is not int or show["version"] != 1:
        raise ScoreError("无法识别清单版本，需要 version 1。")
    label(show.get("title"), "title")
    integer(show.get("opening_ms"), "opening_ms")
    equipment = object_at(show.get("projectors"), "projectors")
    for bank in BANKS:
        machine = object_at(equipment.get(bank), f"projectors.{bank}")
        integer(machine.get("advance_ms"), f"{bank} advance_ms", 1)
        integer(machine.get("capacity"), f"{bank} capacity", 1, 1000)
    slides = show.get("slides")
    if not isinstance(slides, list) or not slides:
        raise ScoreError("作品至少需要一张图片。")
    seen = set()
    for i, slide in enumerate(slides, 1):
        object_at(slide, f"片 {i}")
        label(slide.get("title"), f"片 {i} 名称")
        name = label(slide.get("image"), f"片 {i} 文件名")
        rel = Path(name)
        path = (root / rel).resolve()
        if rel.is_absolute() or not path.is_relative_to(root.resolve()):
            raise ScoreError(f"片 {i} 路径必须在作品目录内。")
        if images and path not in seen:
            try:
                check_image(path)
            except (OSError, ValueError, Image.DecompressionBombError) as exc:
                raise ScoreError(f"片 {i} 无法读取 {name}：{exc}") from exc
            seen.add(path)
        integer(slide.get("hold_ms"), f"片 {i} hold_ms")
        integer(slide.get("fade_ms"), f"片 {i} fade_ms")
        if slide.get("curve") not in CURVES:
            raise ScoreError(f"片 {i} curve 可选 linear 或 smooth。")


@dataclass(frozen=True)
class Segment:
    start: int
    end: int
    left: int | None
    right: int | None
    curve: str


@dataclass
class Performance:
    segments: list
    trays: dict
    cues: list
    windows: list
    total_ms: int


def compile_show(show, root, images=True):
    validate(show, root, images)
    slides = show["slides"]
    trays = {b: [] for b in BANKS}
    cues, segments, windows, conflicts = [], [], [], []
    time = 0

    def section(length, left, right, curve):
        nonlocal time
        if length:
            segments.append(Segment(time, time+length, left, right, curve))
        time += length

    def cue(at, op, source, target, duration=0, curve="", detail=""):
        cues.append({"at_ms": at, "action": op, "from": source, "to": target,
                     "duration_ms": duration, "curve": curve, "operator": detail})

    for i, slide in enumerate(slides):
        bank, slot = BANKS[i % 2], i//2+1
        if slot > show["projectors"][bank]["capacity"]:
            raise ScoreError(f"{bank} 机第 {slot} 孔超出托盘容量。")
        trays[bank].append({"slot": slot, "scene": i+1, "title": slide["title"], "image": slide["image"]})

    def gate(i):
        return f"{BANKS[i%2]}{i//2+1:02}"

    opening = show["opening_ms"]
    cue(0, "OPEN", "BLACK", gate(0), opening, "linear", "两机已对光，首片已预装；起 A 灯")
    section(opening, None, 0, "linear")

    for i, slide in enumerate(slides):
        hold = slide["hold_ms"]
        # Previous slide's lamp went dark exactly at this boundary. The same
        # machine is next needed at the END of the current slide's solo hold.
        if 0 < i < len(slides)-1:
            bank = BANKS[(i-1)%2]
            required = show["projectors"][bank]["advance_ms"]
            spare = hold-required
            windows.append({"bank": bank, "from": gate(i-1), "to": gate(i+1),
                            "start_ms": time, "ready_ms": time+required,
                            "deadline_ms": time+hold, "margin_ms": spare})
            if spare < 0:
                conflicts.append(f"第 {i+1} 幕「{slide['title']}」{bank} 机换片可用 {hold} ms，"
                                 f"需要 {required} ms；将本幕 hold_ms 至少增加 {-spare} ms。")
            cue(time, "ADVANCE", gate(i-1), gate(i+1), required, "", f"{bank} 灯已暗，向前走一孔")
        section(hold, i, i, "linear")
        last = i == len(slides)-1
        nxt = None if last else i+1
        cue(time, "CLOSE" if last else "DISSOLVE", gate(i), "BLACK" if last else gate(i+1),
            slide["fade_ms"], slide["curve"], "收末灯" if last else "前灯降至零，后灯升至满光")
        section(slide["fade_ms"], i, nxt, slide["curve"])
    if conflicts:
        raise ScoreError("\n".join(conflicts))
    if not 0 < time <= MAX_MS:
        raise ScoreError("总演出时长应大于 0 且不超过 24 小时。")
    cue(time, "END", "BLACK", "BLACK", detail="两灯归零，结束")
    return Performance(segments, trays, cues, windows, time)


def progress(segment, time):
    if segment.left == segment.right:
        return 0.0
    u = min(1.0, max(0.0, (time-segment.start)/(segment.end-segment.start)))
    return u*u*(3-2*u) if segment.curve == "smooth" else u


def timestamp(ms):
    mins, rem = divmod(ms, 60000)
    sec, sub = divmod(rem, 1000)
    return f"{mins:02}:{sec:02}.{sub:03}"
