"""Strict static SFZ subset. Unknown regional opcodes always carry uncertainty."""
from dataclasses import asdict, dataclass
from pathlib import Path
import math
import re

from coverage_map import Zone


class MapError(ValueError):
    pass


def integer(value, low, high):
    if not re.fullmatch(r"[+-]?\d+", value):
        raise ValueError(f"需要整数，得到 {value!r}")
    n = int(value)
    if not low <= n <= high:
        raise ValueError(f"{n} 超出 {low}..{high}")
    return n


def note(value):
    if re.fullmatch(r"[+-]?\d+", value):
        return integer(value, 0, 127)
    match = re.fullmatch(r"([a-gA-G])([#b]?)(-?\d+)", value)
    if not match:
        raise ValueError(f"无效音名 {value!r}，示例 C4 或 60")
    name, accidental, octave = match.groups()
    pitch = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)[name.lower()]
    pitch += {"#": 1, "b": -1, "": 0}[accidental]
    return integer(str((int(octave) + 1) * 12 + pitch), 0, 127)


@dataclass(frozen=True)
class Entry:
    value: str
    file: str
    line: int
    scope: str
    opcode: str


@dataclass
class Region:
    id: int
    file: str
    line: int
    ops: dict
    keys: tuple
    velocities: tuple
    trigger: str
    cc: dict
    rand: tuple
    seq: tuple
    unknown: tuple

    def describe(self):
        return dict(id=self.id, file=self.file, line=self.line, sample=self.ops["sample"].value,
                    keys=self.keys, velocities=self.velocities, trigger=self.trigger,
                    unknown=list(self.unknown),
                    provenance={k: asdict(v) for k, v in self.ops.items()})


SCOPES = ("global", "master", "group", "region")
# Playback-only settings that do not choose the triggering note or velocity.
PLAYBACK = set("""volume pan width position tune transpose pitch_keycenter pitch_keytrack
ampeg_attack ampeg_decay ampeg_hold ampeg_sustain ampeg_release ampeg_delay
amp_veltrack loop_mode loop_start loop_end offset end cutoff resonance fil_type
group off_by off_mode output sample_quality polyphony note_polyphony
global_label master_label group_label region_label""".split())
PLAYBACK.update(f"amp_velcurve_{index}" for index in range(128))
MODELED = {"lokey", "hikey", "lovel", "hivel", "sample", "trigger",
           "lorand", "hirand", "seq_length", "seq_position"}
CC = re.compile(r"(lo|hi)cc(\d+)\Z")
TOKEN = re.compile(r"<([^<>\s]+)>|(?<!\S)([A-Za-z_][A-Za-z0-9_]*)\s*=|(?<=>)([A-Za-z_][A-Za-z0-9_]*)\s*=")


def make_region(number, header, ops):
    path, line = header

    def get(name, default, converter):
        if name not in ops:
            return default
        item = ops[name]
        try:
            return converter(item.value)
        except ValueError as exc:
            raise MapError(f"{item.file}:{item.line}: {name}: {exc}") from exc

    def unit(v):
        value = float(v)
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("随机阈值需要在 [0,1] 内")
        return value

    def pair(lo, hi, low, high, converter):
        a, b = get(lo, low, converter), get(hi, high, converter)
        if a > b:
            raise MapError(f"{path}:{line}: 区域 {number} 的 {lo}={a} 大于 {hi}={b}")
        return a, b

    if "sample" not in ops:
        raise MapError(f"{path}:{line}: 区域 {number} 缺少 sample")
    keys = pair("lokey", "hikey", 0, 127, lambda x: -1 if x == "-1" else note(x))
    velocities = pair("lovel", "hivel", 1, 127, lambda x: integer(x, 0, 127))
    random_range = pair("lorand", "hirand", 0., 1., unit)
    if random_range[0] == random_range[1]:
        raise MapError(f"{path}:{line}: lorand 与 hirand 定义了空区间")
    seq = (get("seq_length", 1, lambda v: integer(v, 1, 100)),
           get("seq_position", 1, lambda v: integer(v, 1, 100)))
    if seq[1] > seq[0]:
        raise MapError(f"{path}:{line}: seq_position 超过 seq_length")
    trigger = get("trigger", "attack", str)
    unknown, cc_numbers = [], set()
    for name in ops:
        match = CC.fullmatch(name)
        if match:
            cc_no = match[2]
            if not 0 <= int(cc_no) <= 127 or cc_no != str(int(cc_no)):
                unknown.append(name)
            else:
                cc_numbers.add(int(cc_no))
        elif name not in MODELED and name not in PLAYBACK:
            unknown.append(name)
    if trigger not in ("attack", "release", "release_key", "first", "legato"):
        unknown.append("trigger")
    cc = {idx: pair(f"locc{idx}", f"hicc{idx}", 0, 127, lambda v: integer(v, 0, 127))
          for idx in sorted(cc_numbers)}
    return Region(number, path, line, dict(ops), keys, velocities, trigger,
                  cc, random_range, seq, tuple(unknown))


def lex(path, n, line):
    line = line.split("//", 1)[0].strip()
    if not line:
        return
    if line.startswith("#") or "$" in line or "/*" in line or "*/" in line:
        raise MapError(f"{path}:{n}: 未支持的预处理或块注释")
    parts = list(TOKEN.finditer(line))
    if not parts or parts[0].start() != 0:
        raise MapError(f"{path}:{n}: 无法解析 {line[:60]!r}")
    for index, marker in enumerate(parts):
        end = parts[index + 1].start() if index + 1 < len(parts) else len(line)
        tail = line[marker.end():end].strip()
        if marker[1]:
            if tail:
                raise MapError(f"{path}:{n}: 标头后有无法解析的文本 {tail!r}")
            yield (None, marker[1])
        else:
            if not tail or "<" in tail or ">" in tail or "=" in tail:
                raise MapError(f"{path}:{n}: 无效或缺失的参数值 {tail!r}")
            yield (marker[2] or marker[3], tail)


def source_lines(path, ancestors=()):
    """Expand quoted includes at their declaration, preserving lexical scope."""
    resolved = path.resolve()
    if resolved in ancestors:
        raise MapError(f"{path}: 循环引用 " + " → ".join(map(str, (*ancestors, resolved))))
    if len(ancestors) >= 64:
        raise MapError(f"{path}: include 嵌套最多 64 层")
    try:
        with path.open(encoding="utf-8-sig") as stream:
            for line, raw in enumerate(stream, 1):
                include = re.fullmatch(r'\s*#include\s+"([^"]+)"\s*(?://.*)?', raw.rstrip())
                if include:
                    child = Path(include[1])
                    if child.is_absolute():
                        raise MapError(f"{path}:{line}: include 需要相对路径")
                    try:
                        yield from source_lines(path.parent / child, (*ancestors, resolved))
                    except MapError as exc:
                        raise MapError(f"{path}:{line}: {exc}") from exc
                else:
                    yield path, line, raw
    except OSError as exc:
        raise MapError(f"{path}: {exc.strerror}") from exc


def parse(path):
    path = Path(path)
    frames = [{} for _ in SCOPES]
    result, active, pending = [], None, None

    def finish():
        if pending:
            fields = {}
            for frame in frames:
                fields.update(frame)
            result.append(make_region(len(result) + 1, pending, fields))

    for path, line, raw in source_lines(path):
        for key, val in lex(str(path), line, raw):
            if key is None:
                finish()
                pending = None
                if val == "control":
                    active = val
                    continue
                if val not in SCOPES:
                    raise MapError(f"{path}:{line}: 未支持的标头 <{val}>")
                active = val
                for idx in range(SCOPES.index(active), len(SCOPES)):
                    frames[idx] = {}
                if active == "region":
                    pending = str(path), line
                continue
            if active is None:
                raise MapError(f"{path}:{line}: {key} 之前需要标头")
            if active == "control":
                if key != "default_path":
                    raise MapError(f"{path}:{line}: 未支持的 control 操作码 {key}")
                continue
            item = Entry(val, str(path), line, active, key)
            fields = frames[SCOPES.index(active)]
            if key == "key":
                fields.update(lokey=item, hikey=item, pitch_keycenter=item)
            else:
                fields[key] = item
    finish()
    if not result:
        raise MapError(f"{path}: 没有 region")
    return result


def evaluate(region, ctx):
    """Return eligibility and unresolved conditions for a declared event class."""
    t = region.trigger
    attack = t in ("attack", "first", "legato")
    if "trigger" not in region.unknown:
        if (ctx["event"] == "attack" and not attack) or (ctx["event"] != "attack" and t != ctx["event"]):
            return None
    unresolved = [f"{k}={region.ops[k].value}" for k in region.unknown]
    if t in ("first", "legato"):
        if ctx["phrase"] is None:
            unresolved.append("phrase=" + t)
        elif ctx["phrase"] != t:
            return None
    for idx, (lo, hi) in region.cc.items():
        if (lo, hi) == (0, 127):
            continue
        if idx not in ctx["cc"]:
            unresolved.append(f"CC{idx} ∈ [{lo},{hi}]")
        elif not lo <= ctx["cc"][idx] <= hi:
            return None
    if region.rand != (0., 1.):
        lo, hi = region.rand
        if ctx["rand"] is None:
            unresolved.append(f"rand ∈ [{lo},{hi})")
        elif not lo <= ctx["rand"] < hi:
            return None
    length, pos = region.seq
    if length != 1:
        if ctx["strike"] is None:
            unresolved.append(f"seq_position={pos}/{length}")
        elif (ctx["strike"] - 1) % length + 1 != pos:
            return None
    return unresolved


def candidates(regions, ctx):
    zones, conditions = [], {}
    for r in regions:
        reasons = evaluate(r, ctx)
        if reasons is not None:
            zones.append(Zone(r.id, r.keys, r.velocities, not reasons))
            conditions[r.id] = reasons
    return zones, conditions
