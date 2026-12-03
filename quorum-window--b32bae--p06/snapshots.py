"""Read a deliberately bounded VFREEBUSY interchange profile."""
import hashlib
import re
from collections import defaultdict
from datetime import datetime, timezone

from timeline import Fact, stamp


def require(condition, message):
    if not condition:
        raise ValueError(message)


def utc_cli(text):
    require(isinstance(text, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", text),
            "使用 YYYY-MM-DDTHH:MM:SSZ 的 UTC 时刻")
    return int(datetime.fromisoformat(text).timestamp())


def utc_ics(text):
    require(re.fullmatch(r"[0-9]{8}T[0-9]{6}Z", text), "ICS 时刻需要 UTC 秒精度")
    return int(datetime.strptime(text, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).timestamp())


def period(text):
    fields = text.split("/")
    require(len(fields) == 2, "FREEBUSY 期间需要起点/终点或起点/时长")
    left, tail = fields
    start = utc_ics(left)
    if tail.startswith(("P", "+P")):
        # RFC 5545 duration: weeks alone, or days and/or time. H/M/S in order.
        m = re.fullmatch(r"\+?P(?:(?P<w>[0-9]+)W|(?:(?P<d>[0-9]+)D)?(?:T(?:(?P<h>[0-9]+)H)?(?:(?P<m>[0-9]+)M)?(?:(?P<s>[0-9]+)S)?)?)", tail)
        require(m and not tail.endswith("T"), "不支持的 RFC 时长")
        require(not (m["h"] and m["s"] and not m["m"]), "小时和秒之间缺少分钟分量")
        end = start + sum(int(m[k] or 0)*n for k, n in zip("wdhms", [604800, 86400, 3600, 60, 1]))
    else:
        end = utc_ics(tail)
    require(end > start, "期间长度必须大于零")
    return start, end


def parse_line(line):
    # A parameter can quote a colon or semicolon (e.g. CN="Team: West").
    pattern = r'^((?:[^":]|"[^"]*")*):(.*)$'
    match = re.fullmatch(pattern, line)
    require(match, "ICS 内容行缺少合法的属性名或分隔符")
    head, value = match.groups()
    parts = re.split(r';(?=(?:[^"]*"[^"]*")*[^"]*$)', head)
    name = parts[0].upper()
    require(re.fullmatch("[A-Z0-9-]+", name), "ICS 属性名无效")
    params = {}
    for pair in parts[1:]:
        k, sep, v = pair.partition("=")
        k = k.upper()
        require(sep and re.fullmatch("[A-Z0-9-]+", k) and v and k not in params, "ICS 参数无效或重复")
        params[k] = v.strip('"').upper()
    return name, params, value


def sections(raw):
    # Unfold bytes first so a UTF-8 code point split at the fold is restored.
    unfolded = re.sub(rb"\r?\n[ \t]", b"", raw)
    lines = unfolded.decode("utf-8-sig").splitlines()
    calendar = defaultdict(list)
    blocks = []
    target = None
    closed = False
    for line in lines:
        name, params, value = parse_line(line)
        if name == "BEGIN":
            tag = value.upper()
            if tag == "VCALENDAR" and target is None and not closed:
                target = calendar
            elif tag == "VFREEBUSY" and target is calendar:
                target = defaultdict(list)
                blocks.append(target)
            else:
                raise ValueError("只接受 VCALENDAR 中的 VFREEBUSY 组件")
        elif name == "END":
            if target is calendar and value.upper() == "VCALENDAR":
                target = None
                closed = True
            elif target is not None and target is not calendar and value.upper() == "VFREEBUSY":
                target = calendar
            else:
                raise ValueError("ICS 组件闭合顺序有误")
        else:
            require(target is not None, "属性落在 VCALENDAR 之外")
            target[name].append((params, value))
    require(closed and target is None and blocks, "ICS 缺少完整的忙时组件")
    return calendar, blocks


def field(obj, key, required=True, plain=False):
    values = obj.get(key, [])
    require(len(values) <= 1, key+" 重复")
    if not values:
        require(not required, "缺少 "+key)
        return None
    params, value = values[0]
    require(value and (not plain or not params), key+" 值或参数不受支持")
    return value


def alias(code):
    require(isinstance(code, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", code), "代号应是 1–32 位字母、数字、横线或下划线，并以字母开头")
    return code


def identity(value):
    require(isinstance(value, str) and value, "缺少来源主体")
    scheme, sep, address = value.partition(":")
    if sep and scheme.lower() == "mailto":
        local, at, domain = address.rpartition("@")
        require(at and local and domain and not any(c in address for c in "?#,<> ") and "@" not in local,
                "mailto 需要单一邮箱地址")
        return "mailto:" + local + "@" + domain.lower()
    return scheme.lower() + sep + address if sep else value


def binding_for(raw, person, spec, calendar, blocks, method):
    binding = spec.get("binding")
    if method:
        require("binding" not in spec, "本地来源绑定仅适用于未标注 METHOD 的 Busy Veil 原件")
        return None
    require(isinstance(binding, dict), "无 METHOD，Busy Veil 原件需要 binding 来源绑定")
    require(binding.keys() == {"profile","person","subject","reference","sha256"}
            and binding["profile"] == "busy-veil", "Busy Veil 绑定需要 profile、person、subject、reference、sha256")
    require(binding["person"] == person, "绑定的代号与清单不一致")
    alias(binding["reference"])
    require(isinstance(binding["subject"], str) and binding["subject"].lower().startswith(("mailto:", "urn:"))
            and len(binding["subject"].split(":", 1)[1]) > 0, "绑定主体需要 mailto 地址或稳定的本地 URN")
    require(hashlib.sha256(raw).hexdigest() == binding["sha256"], "原件 SHA-256 与本地来源绑定不一致")
    require(field(calendar, "PRODID", plain=True) == "-//Busy Veil//EN" and len(blocks) == 1
            and set(calendar) == {"VERSION", "PRODID"}, "绑定仅适用于单组件 Busy Veil 导出")
    block = blocks[0]
    require(block.keys() <= {"DTSTART","DTEND","DTSTAMP","UID","FREEBUSY"} and "DTSTART" in block and "DTEND" in block,
            "Busy Veil 原件必须有内置覆盖，并仅含发布器支持的忙时属性")
    require(all(not params for params, _ in block.get("FREEBUSY", [])), "Busy Veil 原件仅支持发布器的默认忙时类型")
    return binding


def snapshot(raw, person, ident, spec):
    require(spec.get("complete") is True, "需要 complete: true 的完整快照声明")
    calendar, blocks = sections(raw)
    require(field(calendar, "VERSION", plain=True) == "2.0", "只接受 VERSION:2.0")
    field(calendar, "PRODID")
    require(not {"FREEBUSY", "DTSTART", "DTEND", "ATTENDEE", "ORGANIZER", "UID", "DTSTAMP", "REQUEST-STATUS"} & calendar.keys(),
            "忙时属性必须位于 VFREEBUSY 内")
    declared = field(calendar, "METHOD", required=False, plain=True)
    if declared is not None:
        require(declared.upper() in ("PUBLISH", "REPLY"), "需要明确的 METHOD:PUBLISH 或成功的 METHOD:REPLY")
    binding = binding_for(raw, person, spec, calendar, blocks, declared)
    method = "LOCAL-PUBLISH" if binding else declared.upper()
    require(method != "REPLY" or len(blocks) == 1, "REPLY 必须对应一个返回主体")
    external = spec.get("external_coverage")
    facts, records, identities = [], [], set()
    for i, block in enumerate(blocks, 1):
        source = f"{ident}.{i}"
        require(not {"METHOD", "PRODID", "VERSION"} & block.keys(), "日历属性必须位于 VCALENDAR 内")
        require(not {"RRULE","RDATE","EXDATE","DURATION"} & block.keys(), "忙时组件不能包含递归或组件总时长")
        field(block, "UID")
        utc_ics(field(block, "DTSTAMP", plain=True))
        owner = binding["subject"] if binding else field(block, "ORGANIZER")
        if method == "REPLY":
            owner = field(block, "ATTENDEE")
        else:
            require("ATTENDEE" not in block and "REQUEST-STATUS" not in block, "发布件出现应答专用属性")
        identities.add(identity(owner))
        for _, status in block.get("REQUEST-STATUS", []):
            require(status.split(";")[0] == "2.0", "回复未明确成功或数据被截断")
        start = field(block, "DTSTART", False, True)
        end = field(block, "DTEND", False, True)
        if start and end:
            require(external is None, "嵌入覆盖与外部覆盖不能同时指定")
            left, right = utc_ics(start), utc_ics(end)
            provenance = "DTSTART/DTEND"
        else:
            require(len(blocks) == 1 and isinstance(external, dict), "缺少覆盖，请为单组件文件补 external_coverage 及来源代号")
            left, right = utc_cli(external.get("start")), utc_cli(external.get("end"))
            require((not start or left == utc_ics(start)) and (not end or right == utc_ics(end)), "外部覆盖与已有边界不一致")
            provenance = "external/"+alias(external.get("reference"))
        require(left < right, "覆盖结束须晚于开始")
        facts.append(Fact(person, "covered", source, left, right))
        periods = []
        for params, value in block.get("FREEBUSY", []):
            require(params.keys() <= {"FBTYPE", "VALUE"} and params.get("VALUE", "PERIOD") == "PERIOD", "不支持的 FREEBUSY 参数")
            fbtype = params.get("FBTYPE", "BUSY")
            kinds = {"BUSY": "busy", "BUSY-UNAVAILABLE": "busy", "BUSY-TENTATIVE": "tentative", "FREE": "free"}
            require(fbtype in kinds, "不支持的 FBTYPE")
            for entry in value.split(","):
                a, b = period(entry)
                require(left <= a < b <= right, "FREEBUSY 期间超出该组件的声明覆盖")
                ref = f"{source}/{len(periods)+1}"
                facts.append(Fact(person, kinds[fbtype], ref, a, b))
                periods.append({"ref": ref, "fbtype": fbtype, "start": stamp(a), "end": stamp(b)})
        records.append({"ref": source, "person": person, "method": method, "complete": True,
                        "coverage_source": provenance, "start": stamp(left), "end": stamp(right),
                        "sha256": hashlib.sha256(raw).hexdigest(), "periods": periods})
        if binding:
            records[-1]["binding"] = {"profile": "busy-veil", "person": person, "reference": binding["reference"],
                                      "sha256": binding["sha256"]}
    require(len(identities) == 1, "同一快照含多个主体，请拆分")
    return facts, records, identities.pop()
