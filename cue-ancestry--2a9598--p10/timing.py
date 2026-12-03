"""Resolve a documented, plain-text subset of TTML media timing."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
import hashlib
import re
from xml.etree import ElementTree as ET

TT = "{http://www.w3.org/ns/ttml}"
PARAM = "{http://www.w3.org/ns/ttml#parameter}"
STYLE = "{http://www.w3.org/ns/ttml#styling}"
XML = "{http://www.w3.org/XML/1998/namespace}"
TIMING = ("begin", "end", "dur", "timeContainer")
LIMIT = 8 * 1024 * 1024


class InputError(ValueError):
    pass


class Builder(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise InputError("不接受 DTD 或实体声明")


def integer(value, label):
    if not re.fullmatch(r"[0-9]{1,18}", value) or int(value) < 1:
        raise InputError(f"{label} 需要 1 至 18 位正整数，收到 {value!r}")
    return int(value)


@dataclass(frozen=True)
class Rates:
    nominal: int
    frames: F
    sub: int
    ticks: F

    @classmethod
    def read(cls, tt):
        def attr(name, default):
            return tt.get(PARAM + name, default)
        if attr("timeBase", "media") != "media":
            raise InputError("仅支持 media 时基，收到 " + attr("timeBase", "media"))
        nominal = integer(attr("frameRate", "30"), "frameRate")
        parts = attr("frameRateMultiplier", "1 1").split()
        if len(parts) != 2:
            raise InputError("frameRateMultiplier 需要分子和分母")
        top, bottom = (integer(p, "frameRateMultiplier") for p in parts)
        frames = F(nominal * top, bottom)
        sub = integer(attr("subFrameRate", "1"), "subFrameRate")
        ticks = frames * sub if PARAM + "frameRate" in tt.attrib else F(1)
        if PARAM + "tickRate" in tt.attrib:
            ticks = F(integer(attr("tickRate", ""), "tickRate"))
        return cls(nominal, frames, sub, ticks)

    def parse(self, raw, where):
        if len(raw) > 120:
            raise InputError(f"{where} 时间表达式过长")
        offset = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(ms|[hmsft])", raw)
        if offset:
            unit = {"h": 3600, "m": 60, "s": 1, "ms": F(1, 1000),
                    "f": 1 / self.frames, "t": 1 / self.ticks}
            return F(offset[1]) * unit[offset[2]]
        clock = re.fullmatch(r"([0-9]{2,}):([0-5][0-9]):([0-5][0-9])(?:(\.[0-9]+)|:([0-9]{2,})(?:\.([0-9]+))?)?", raw)
        if clock:
            hours, minutes, seconds, fraction, frames, sub = clock.groups()
            if int(frames or 0) >= self.nominal or int(sub or 0) >= self.sub:
                raise InputError(f"{where} 帧号或子帧超出时基范围 {raw!r}")
            return (3600 * int(hours) + 60 * int(minutes) + int(seconds)
                    + F(fraction or 0) + (int(frames or 0) + F(int(sub or 0), self.sub)) / self.frames)
        raise InputError(f"{where} 不支持的时间表达式 {raw!r}")


def elements_with_paths(el, path="/tt", depth=0):
    if depth > 64:
        raise InputError("XML 嵌套超过 64 层")
    yield el, path
    counts = Counter()
    for child in el:
        name = child.tag.rsplit("}", 1)[-1]
        counts[name] += 1
        yield from elements_with_paths(child, f"{path}/{name}[{counts[name]}]", depth + 1)


def validate_profile(tt):
    if tt.tag != TT + "tt":
        raise InputError("根元素必须是 TTML 命名空间中的 tt")
    ids = set()
    for el, path in elements_with_paths(tt):
        ident = el.get(XML + "id")
        if ident is not None:
            if not ident or ident in ids:
                raise InputError(f"空或重复的 xml:id {ident!r}")
            ids.add(ident)
        if el.get(XML + "space", "default") != "default":
            raise InputError("仅支持 xml:space=default")
        if el.tag in {TT + k for k in ("set", "animate", "animation", "audio", "image")}:
            raise InputError("当前文本导出不支持 " + el.tag.removeprefix(TT))
        for property_name, default in (("display", "auto"), ("visibility", "visible"), ("opacity", "1")):
            value = el.get(STYLE + property_name)
            if value is not None and value.strip() != default:
                raise InputError(f"{path} 纯文本导出不能保留可见性属性 tts:{property_name}={value!r}")
        for name in el.attrib:
            local = name.rsplit("}", 1)[-1]
            if local in {"condition", "repeatCount", "repeatDur"}:
                raise InputError(f"不支持影响显示或时间的属性 {local}")
            if local in (*TIMING, "timeBase", "frameRate", "tickRate", "subFrameRate", "frameRateMultiplier"):
                if local in TIMING:
                    if name != local or el.tag not in {TT + k for k in ("body", "div", "p")}:
                        raise InputError(f"不支持 {el.tag} 上的 {name}")
                elif el is not tt or name != PARAM + local:
                    raise InputError(f"时间参数 {local} 应在 tt 上使用 ttp 命名空间")
    if any(el.tag not in (TT + "head", TT + "body") for el in tt):
        raise InputError("tt 只接受 head 与 body")
    bodies = tt.findall(TT + "body")
    if len(bodies) != 1:
        raise InputError("需要且只接受一个 body")
    return bodies[0]


def paragraph(el, path):
    if el.get("timeContainer", "par") != "par":
        raise InputError(f"{path} 当前仅支持 par 段落，支持 body/div 上的 seq")
    chunks = [[]]
    def walk(node):
        chunks[-1].append(node.text or "")
        for child in node:
            if child.tag == TT + "br" and not len(child) and not child.text:
                chunks.append([])
            elif child.tag == TT + "span":
                walk(child)
            else:
                raise InputError(f"{path} 只支持无定时 span 和 br，收到 {child.tag}")
            chunks[-1].append(child.tail or "")
    walk(el)
    lines = [re.sub(r"[ \t\r\n]+", " ", "".join(group)).strip(" ") for group in chunks]
    # Blank physical lines would terminate a WebVTT cue.
    return "\n".join(line for line in lines if line)


def nearest_ms(value):
    return (value * 1000 + F(1, 2)) // 1


def resolve(raw, filename):
    if len(raw) > LIMIT:
        raise InputError("输入上限 8 MiB")
    try:
        tt = ET.fromstring(raw, parser=ET.XMLParser(target=Builder()))
    except (ET.ParseError, LookupError) as exc:
        raise InputError(f"XML 解析失败 {exc}") from exc
    body = validate_profile(tt)
    rates = Rates.read(tt)
    nodes, cues = {}, []

    def visit(el, path, parent, base, anchor, cap, limiter):
        if el.tag not in (TT + "body", TT + "div", TT + "p"):
            raise InputError(f"{path} 不支持元素 {el.tag}")
        kind = el.tag.removeprefix(TT)
        mode = el.get("timeContainer", "par")
        if mode not in ("par", "seq"):
            raise InputError(f"{path} timeContainer 需为 par 或 seq")
        attrs = {k: el.attrib[k] for k in TIMING if k in el.attrib}
        def t(k):
            return rates.parse(attrs[k], path + "/@" + k)
        start = base + (t("begin") if "begin" in attrs else 0)
        candidates = {}
        if "end" in attrs:
            candidates["end"] = base + t("end")
            if candidates["end"] < start:
                raise InputError(f"{path} end 早于 begin")
        if "dur" in attrs:
            candidates["dur"] = start + t("dur")
        own_end = min(candidates.values(), default=None)
        limit = cap
        bound_by = limiter
        if own_end is not None and (cap is None or own_end <= cap):
            limit, bound_by = own_end, path
        node = nodes[path] = dict(parent=parent, xml_id=el.get(XML + "id"), role=kind,
            mode=mode, attrs=attrs, anchor=anchor, anchor_s=str(base), start_s=str(start),
            candidates_s={k: str(v) for k, v in candidates.items()})
        witnesses = []
        if kind == "p":
            txt = paragraph(el, path)
            if limit is None and txt:
                raise InputError(f"{path} 段落终点无界；请补充父级 end 或段落 dur")
            end = limit if txt or own_end is not None else min(start, limit) if limit is not None else start
            end_source = bound_by if end == limit else "empty"
            if txt:
                cue_id = f"C{len(cues) + 1:04d}"
                begin_ms, end_ms = nearest_ms(start), nearest_ms(end)
                status = "exported" if end_ms > begin_ms else "below-ms"
                if end <= start:
                    status = "outside" if end < start else "zero"
                cues.append(dict(id=cue_id, path=path, text=txt, status=status, start_s=str(start),
                                 end_s=str(end), start_ms=begin_ms, end_ms=end_ms))
        else:
            if (el.text or "").strip() or any((child.tail or "").strip() for child in el):
                raise InputError(f"{path} 段落外不接受正文")
            previous = None
            previous_end = start
            last_end = start
            count = Counter()
            for child in el:
                tag = child.tag.removeprefix(TT)
                if child.tag not in (TT + "p", TT + "div") or (kind == "body" and tag != "div"):
                    raise InputError(f"{path} 不支持子元素 {tag}")
                count[tag] += 1
                child_path = f"{path}/{tag}[{count[tag]}]"
                serial = mode == "seq" and previous is not None
                previous_end = visit(child, child_path, path, previous_end if serial else start,
                    previous + ":end" if serial else path + ":begin", limit, bound_by)
                previous = child_path
                if previous_end > last_end or (mode == "seq" and previous_end == last_end):
                    witnesses.clear()
                if previous_end >= last_end:
                    witnesses.append(child_path)
                last_end = max(last_end, previous_end)
            end = limit if own_end is not None else min(last_end, limit) if limit is not None else last_end
            end_source = bound_by if end == limit else ("children" if witnesses else "empty")
        node.update(end_s=str(end), end_source=end_source,
                    end_children=witnesses if end_source == "children" else [])
        # A fully clipped child cannot move a sequence beyond its container.
        return end

    visit(body, "/tt/body[1]", None, F(0), "media:0", None, None)
    return dict(format="cue-ancestry/1", source=filename, sha256=hashlib.sha256(raw).hexdigest(),
                rates=dict(frames=str(rates.frames), subframes=rates.sub, ticks=str(rates.ticks)),
                nodes=nodes, cues=cues)
