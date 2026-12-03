"""Parse half-beat classroom notation and find every legal whole-score shift."""
from dataclasses import dataclass
import re

STEPS = (0, 2, 4, 5, 7, 9, 11)
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def midi(note):
    match = re.fullmatch(r"([A-G])([#b]?)([0-8])", note) if isinstance(note, str) else None
    if not match:
        raise ValueError(f"音高 {note!r} 无效，请用 C4、Db4 或 C#4。")
    letter, alter, octave = match.groups()
    return 12 * (int(octave) + 1) + STEPS["CDEFGAB".index(letter)] + {"": 0, "#": 1, "b": -1}[alter]


def name(pitch):
    return f"{NAMES[pitch % 12]}{pitch // 12 - 1}"


@dataclass(frozen=True)
class Event:
    start: int
    length: int
    pitch: int | None
    held: bool


def validate(score):
    if not isinstance(score, dict) or score.get("format") != "pendant/1":
        raise ValueError("谱面需要 format 字段 pendant/1。")
    for key in ["title", "instrument"]:
        field = score.get(key)
        if not isinstance(field, str) or not 1 <= len(field.strip()) <= 70 or not field.isprintable():
            raise ValueError(f"{key} 应为 1–70 字的单行文字。")
    for key, low, high in [("tempo", 40, 220), ("beats_per_bar", 2, 4)]:
        if type(score.get(key)) is not int or not low <= score[key] <= high:
            raise ValueError(f"{key} 需要 {low}–{high} 范围的整数。")
    if not isinstance(score.get("chart"), dict) or not score["chart"]:
        raise ValueError("chart 需要至少一个音高与四孔状态。")
    chart = {}
    for note, holes in score["chart"].items():
        pitch = midi(note)
        if pitch in chart or not isinstance(holes, str) or not re.fullmatch("[xoh]{4}", holes):
            raise ValueError(f"{note} 指法重复或有误。四位 x、o、h 表示全闭、全开、半闭。")
        chart[pitch] = holes
    bars = score.get("bars")
    if not isinstance(bars, list) or not 1 <= len(bars) <= 64:
        raise ValueError("bars 需要 1–64 小节。")
    events = []
    tick = 0
    span = score["beats_per_bar"] * 2
    for i, bar in enumerate(bars, start=1):
        if not isinstance(bar, str):
            raise ValueError(f"第 {i} 小节应为字符串。")
        for token in bar.split():
            match = re.fullmatch(r"(~?)([A-G][#b]?[0-8]|R)/(1|2|3|4|5|6|7|8)", token)
            if not match:
                raise ValueError(f"第 {i} 小节无法读取 {token!r}，示例 D4/2、~D4/1、R/1。")
            tie, note, units = match.groups()
            pitch = None if note == "R" else midi(note)
            if tie and (not events or pitch is None or events[-1].pitch != pitch):
                raise ValueError(f"第 {i} 小节的延音 {token} 须紧接相同音高。")
            events.append(Event(tick, int(units), pitch, bool(tie)))
            tick += int(units)
        if tick != i * span:
            raise ValueError(f"第 {i} 小节计 {tick - (i-1)*span} 个八分单位，要求 {span} 个。")
    if all(ev.pitch is None for ev in events):
        raise ValueError("这份谱只有休止，没有可移调的音。")
    return chart, events


def solve(chart, events):
    pitches = sorted({ev.pitch for ev in events if ev.pitch is not None})
    lower = min(chart) - pitches[0]
    upper = max(chart) - pitches[-1]
    legal, rejected = [], {}
    for shift in range(lower, upper + 1):
        misses = [name(p) for p in pitches if p + shift not in chart]
        if misses:
            rejected[str(shift)] = misses
        else:
            legal.append(shift)
    return {"source_range": [name(pitches[0]), name(pitches[-1])],
            "chart_range": [name(min(chart)), name(max(chart))],
            "lower_shift": lower, "upper_shift": upper, "legal_shifts": legal,
            "rejected_at_source_notes": rejected}


def sounding(events):
    """Merge tied segments before synthesis, while retaining untied repeated attacks."""
    spans = []
    for ev in events:
        if ev.held:
            old = spans.pop()
            spans.append(Event(old.start, old.length + ev.length, old.pitch, False))
        else:
            spans.append(ev)
    return spans
