"""Compile Scala tuning and a degree score, inspect pitches and render a portable sketch."""
import argparse
import array
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass, replace
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import wave


RATE = 32000
GAP_FRAMES = RATE // 2
FORMAT = "scale-press/1"


def parse_scale(source):
    # A blank first non-comment line is a valid empty SCL description.
    lines = [s for s in source.lstrip("\ufeff").splitlines() if not s.lstrip().startswith("!")]
    if not lines:
        raise ValueError("音阶为空")
    name = lines[0].strip()
    rows = [line.split("!", 1)[0].split() for line in lines[1:]]
    rows = [row[0] for row in rows if row]
    if not rows or not rows[0].isdigit() or not (1 <= int(rows[0]) <= 2048):
        raise ValueError("Scala 音阶缺少有效音级数（1 至 2048）")
    if len(rows) != int(rows[0]) + 1:
        raise ValueError("Scala 声明音级数和条目数不一致")
    ratios = [1.0]
    for index, token in enumerate(rows[1:], 1):
        try:
            if re.fullmatch(r"[+-]?(?:\d+\.\d*|\.\d+)", token):
                ratio = 2 ** (float(token) / 1200)
            elif re.fullmatch(r"[0-9]+(?:/[0-9]+)?", token):
                ratio = float(Fraction(token))
            else:
                raise ValueError
            if not (ratio > 0 and math.isfinite(ratio)):
                raise ValueError
        except (OverflowError, ValueError, ZeroDivisionError):
            raise ValueError(f"Scala 第 {index} 音级无效：{token}") from None
        ratios.append(ratio)
    if ratios[-1] <= 1:
        raise ValueError("本工具要求最后一行周期大于 1/1")
    return name, ratios[:-1], ratios[-1]


@dataclass(frozen=True)
class Event:
    start: int
    end: int
    beats: Fraction
    degrees: tuple
    freqs: tuple
    level: float


@dataclass(frozen=True)
class Piece:
    title: str
    scale: str
    period: float
    bpm: Fraction
    root: float
    tone: str
    events: list


def frequencies(degrees, root, ratios, period):
    pitches = []
    for degree in degrees:
        q, r = divmod(degree, len(ratios))
        freq = root * period ** q * ratios[r]
        if not 10 <= freq < RATE / 2:
            raise ValueError(f"音级 {degree} 越出 10–16000 Hz 合成范围")
        pitches.append(freq)
    return tuple(pitches)


def compile_piece(scl, score):
    scale_name, ratios, period = parse_scale(scl)
    settings = {}
    rows = []
    for line_no, raw in enumerate(score.lstrip("\ufeff").splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if "=" in line:
            key, value = [x.strip() for x in line.split("=", 1)]
            if rows or key not in {"title", "bpm", "root", "tone"} or key in settings or not value:
                raise ValueError(f"谱稿第 {line_no} 行：设置项无效、重复或位于音符后")
            settings[key] = value
        else:
            rows.append((line_no, line.split()))
    if not rows:
        raise ValueError("谱稿没有事件")
    title = settings.get("title", "无题")
    try:
        bpm = Fraction(settings.get("bpm", "100"))
        root = float(settings.get("root", "220"))
    except (ValueError, OverflowError, ZeroDivisionError):
        raise ValueError("bpm 或 root 数值无效") from None
    tone = settings.get("tone", "sine")
    if not (10 <= bpm <= 600 and 10 <= root < RATE / 2 and tone in {"sine", "reed"}):
        raise ValueError("要求 bpm 10–600，root 10–15999.99 Hz，tone 为 sine 或 reed")
    events = []
    elapsed = Fraction(0)
    start = 0
    for line_no, parts in rows:
        try:
            if len(parts) not in {2, 3}:
                raise ValueError("每行填：拍数 音级[,音级] [力度]")
            beats = Fraction(parts[0])
            level = float(parts[2]) if len(parts) == 3 else 0.76
            if beats <= 0 or not (0 < level <= 1):
                raise ValueError("拍数须为正数，力度须在 (0,1] 内")
            elapsed += beats
            end = round(elapsed * 60 * RATE / bpm)
            if end - start < 4 or end > 600 * RATE:
                raise ValueError("音符至少 4 帧，曲长至多 600 秒")
            degrees = () if parts[1] == "." else tuple(int(d) for d in parts[1].split(","))
            if len(degrees) > 16:
                raise ValueError("一个和弦至多 16 音")
            freqs = frequencies(degrees, root, ratios, period)
        except (ValueError, ZeroDivisionError, OverflowError) as error:
            raise ValueError(f"谱稿第 {line_no} 行：{error}") from None
        events.append(Event(start, end, beats, degrees, freqs, level))
        start = end
    return Piece(title, scale_name, period, bpm, root, tone, events)


def oscillator(freqs, tone):
    partials = [(1, 1.0)] if tone == "sine" else [(1, 0.78), (2, 0.14), (3, 0.08)]
    return [(math.tau * freq * n / RATE, gain / len(freqs))
            for freq in freqs for n, gain in partials if freq * n < RATE / 2]


def write_events(wav, events, tone):
    for event in events:
        length = event.end - event.start
        attack = max(1, min(round(0.012 * RATE), length // 4))
        release = max(1, min(round(0.04 * RATE), length // 3))
        waves = oscillator(event.freqs, tone)
        for first in range(0, length, 8192):
            last = min(first + 8192, length)
            if not waves:
                wav.writeframesraw(bytes(2 * (last - first)))
                continue
            samples = array.array("h")
            for i in range(first, last):
                env = min(1, i / attack, (length - i - 1) / release)
                sound = sum(gain * math.sin(omega * i) for omega, gain in waves)
                samples.append(round(29500 * event.level * env * sound))
            if sys.byteorder != "little":
                samples.byteswap()
            wav.writeframesraw(samples.tobytes())


def synthesize(piece, path, events=None, alternate=None):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        write_events(wav, piece.events if events is None else events, piece.tone)
        if alternate is not None:
            wav.writeframesraw(bytes(2 * GAP_FRAMES))
            write_events(wav, alternate, piece.tone)


def compare(piece, project, tuning, target, selection):
    first, last = selection or (1, len(piece.events))
    if not 1 <= first <= last <= len(piece.events):
        raise ValueError(f"事件范围须满足 1 ≤ 起始 ≤ 终止 ≤ {len(piece.events)}")
    name, ratios, period = parse_scale(load_text(tuning, legacy=True))
    events = piece.events[first - 1:last]
    alternate = []
    for index, event in enumerate(events, first):
        try:
            pitches = frequencies(event.degrees, piece.root, ratios, period)
        except (ValueError, OverflowError) as err:
            raise ValueError(f"候选调律在事件 {index} 越界：{err}") from None
        alternate.append(replace(event, freqs=pitches))
    with output_path(target, [project, tuning]) as path:
        synthesize(piece, path, events=events, alternate=alternate)

    frames = events[-1].end - events[0].start
    print(f"《{piece.title}》事件 {first}–{last}，每遍 {frames / RATE:.6f} 秒 → {target}")
    print(f"A 从 0 秒开始：{piece.scale}；B 从 {(frames + GAP_FRAMES) / RATE:.6f} 秒开始：{name}")
    print("事件\t原谱起拍\t音级\tA Hz\tB Hz\t差值 (音分)")
    beat = sum((event.beats for event in piece.events[:first - 1]), Fraction(0))
    for index, (a, b) in enumerate(zip(events, alternate), first):
        if not a.degrees:
            print(f"{index}\t{beat}\t休止")
        for degree, old, new in zip(a.degrees, a.freqs, b.freqs):
            delta = 1200 * math.log2(new / old)
            print(f"{index}\t{beat}\t{degree}\t{old:.4f}\t{new:.4f}\t{delta:+.3f}")
        beat += a.beats


def load_text(path, legacy=False):
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        if legacy:
            return raw.decode("latin-1")
        raise ValueError(f"{path} 需要 UTF-8 编码") from None


@contextmanager
def output_path(target, sources):
    if any(target.resolve() == source.resolve() for source in sources):
        raise ValueError("输出文件与输入文件相同")
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        yield path
        os.replace(path, target)
    finally:
        path.unlink(missing_ok=True)


def open_sources(path):
    data = json.loads(load_text(path))
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError("不支持的作品格式")
    if not all(isinstance(data.get(k), str) for k in ["scl", "score"]):
        raise ValueError("作品缺少音阶或谱稿")
    return data["scl"], data["score"]


def open_piece(path):
    return compile_piece(*open_sources(path))


def unpack_sources(scl, score, directory):
    # Exclusive creation also prevents two concurrent extractions from mixing editions.
    sources = [("scale.scl", scl.encode("utf-8")), ("piece.score", score.encode("utf-8"))]
    try:
        directory.mkdir()
    except FileExistsError:
        raise ValueError(f"编辑目录已存在，请指定一个新目录：{directory}") from None
    with ExitStack() as rollback:
        rollback.callback(directory.rmdir)
        for name, data in sources:
            path = directory / name
            with path.open("xb") as output:
                rollback.callback(path.unlink)
                output.write(data)
        rollback.pop_all()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    build = cmds.add_parser("pack", help="将音阶与谱稿保存为独立作品")
    build.add_argument("scl", type=Path)
    build.add_argument("score", type=Path)
    build.add_argument("project", type=Path)
    unpack = cmds.add_parser("unpack", help="把作品中的音阶、谱稿恢复到新编辑目录")
    unpack.add_argument("project", type=Path)
    unpack.add_argument("directory", type=Path, help="尚不存在的目录")
    ab = cmds.add_parser("compare", help="将同一段乐句按作品调律与候选音阶先后写入 WAV，并列出音分差")
    ab.add_argument("project", type=Path)
    ab.add_argument("tuning", type=Path, help="候选 Scala 音阶")
    ab.add_argument("wav", type=Path)
    ab.add_argument("--events", type=int, nargs=2, metavar=("FIRST", "LAST"),
                    help="从 1 起数的首尾事件编号，均含在内；省略时选整首")
    for name, help_text in [("inspect", "列出拍点与实际频率"), ("render", "从作品生成 WAV")]:
        sub = cmds.add_parser(name, help=help_text)
        sub.add_argument("project", type=Path)
        if name == "render":
            sub.add_argument("wav", type=Path)
        else:
            sub.add_argument("--numbered", action="store_true", help="显示 compare 所用的事件编号")
    args = parser.parse_args()
    try:
        if args.cmd == "pack":
            scl = load_text(args.scl, legacy=True)
            score = load_text(args.score)
            piece = compile_piece(scl, score)
            data = {"format": FORMAT, "scl": scl, "score": score}
            with output_path(args.project, [args.scl, args.score]) as path:
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
            print(f"已保存《{piece.title}》 {args.project}")
            return
        if args.cmd == "unpack":
            scl, score = open_sources(args.project)
            piece = compile_piece(scl, score)
            unpack_sources(scl, score, args.directory)
            print(f"已恢复《{piece.title}》 {args.directory / 'scale.scl'} 和 {args.directory / 'piece.score'}")
            return
        piece = open_piece(args.project)
        if args.cmd == "compare":
            compare(piece, args.project, args.tuning, args.wav, args.events)
        elif args.cmd == "inspect":
            print(f"《{piece.title}》 | {piece.scale} | 周期 ×{piece.period:g} | 根音 {piece.root:g} Hz | {piece.bpm} BPM")
            print(("事件\t" if args.numbered else "") + "起拍\t时值\t音级\tHz")
            beat = Fraction(0)
            for number, event in enumerate(piece.events, 1):
                deg = ",".join(map(str, event.degrees)) or "休止"
                hz = ", ".join(f"{f:.4f}" for f in event.freqs)
                prefix = f"{number}\t" if args.numbered else ""
                print(f"{prefix}{beat}\t{event.beats}\t{deg}\t{hz}")
                beat += event.beats
        else:
            with output_path(args.wav, [args.project]) as path:
                synthesize(piece, path)
            print(f"已导出《{piece.title}》 {piece.events[-1].end / RATE:.3f} 秒，{RATE} Hz 单声道 PCM16 → {args.wav}")
    except (OSError, ValueError, OverflowError) as err:
        parser.exit(2, f"错误：{err}\n")


if __name__ == "__main__":
    main()
