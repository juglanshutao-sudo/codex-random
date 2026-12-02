"""Group identical Unicode outcomes before comparing any two hypotheses."""
import bisect
import codecs
import math
import unicodedata
from collections import Counter, defaultdict

LIMIT = 65536
MIN_MARGIN = .25
MAX_BITS = 7.4
WINDOW = 16
CONTROL = {i for i in range(32) if i not in (9, 10, 13)} | {127}
BOMS = [("utf-32", codecs.BOM_UTF32_LE), ("utf-32", codecs.BOM_UTF32_BE),
        ("utf-16", codecs.BOM_UTF16_LE), ("utf-16", codecs.BOM_UTF16_BE),
        ("utf-8-sig", codecs.BOM_UTF8)]


def readable(text):
    return all(unicodedata.category(c) != "Cc" or c in "\t\n\r" for c in text)


def safe_preview(text, limit=100):
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in text[:limit])


def result(status, reason, **details):
    return dict(status=status, reason=reason, groups=[], excluded=[], evidence=[]) | details


def region_risks(data, profiles, global_encodings, ceiling):
    """Look for a second encoding even if it failed strict decoding of the whole file."""
    counts = Counter(data)
    entropy = -sum((n / len(data)) * math.log2(n / len(data)) for n in counts.values())
    if len(data) >= 12 and entropy <= 2:
        return [dict(kind="low_information", start=0, end=len(data),
                     distinct_bytes=len(counts), entropy_bits=round(abs(entropy), 5))]
    if len(data) < 48:
        return []

    # A window must not cut a character belonging to the full-file winner. When
    # possible end on a whitespace boundary, shared by all supported encodings.
    decoder = codecs.getincrementaldecoder(global_encodings[0])()
    boundaries = [0]
    for i, byte in enumerate(data, 1):
        decoder.decode(bytes([byte]))
        if not decoder.getstate()[0]:
            boundaries.append(i)

    def align(offset, slack):
        available = boundaries[bisect.bisect_left(boundaries, offset - slack):
                               bisect.bisect_right(boundaries, offset + slack)]
        spaces = [n for n in available if n and data[n - 1] in b" \n\t\r"]
        return min(spaces or available, key=lambda n: (abs(n - offset), n))

    def at(offset, slack):
        return align(offset, slack) if 0 < offset < len(data) else offset

    segments = set()
    for width, stride, slack in ((48, 24, 5), (18, 12, 3)):
        starts = set(range(0, len(data) - stride + 1, stride)) | {len(data) - width}
        for start in starts:
            segments.add((at(start, slack), at(min(start + width, len(data)), slack)))
    conflicts = []
    for start, end in sorted(segments):
        chunk = data[start:end]
        short = len(chunk) < 24
        if len(chunk) < 12 or sum(b >= 128 for b in chunk) < (4 if short else 6):
            continue
        texts = {}
        for enc in {p.enc for p in profiles}:
            try:
                val = chunk.decode(enc)
            except UnicodeDecodeError:
                continue
            if readable(val):
                texts[enc] = val
        local = defaultdict(list)
        for p in profiles:
            if p.enc in texts:
                local[texts[p.enc]].append((sum(p.bits(chunk)) / len(chunk), p.enc, p.lang))
        if len(local) < 2:
            continue
        ordered = sorted((min(models), val) for val, models in local.items())
        (score, enc, lang), winning_text = ordered[0]
        whole_text = texts[global_encodings[0]]
        if winning_text == whole_text:
            continue
        # Compare against the cheapest model for the same Unicode text. A language
        # switch that keeps the same encoding is therefore not an encoding switch.
        (global_score, global_enc, global_lang) = min(local[whole_text])
        gain = global_score - score
        separation = ordered[1][0][0] - score
        required_gain, required_separation = (1.4, .65) if short else (1.0, .45)
        if score <= ceiling and gain >= required_gain and separation >= required_separation:
            conflicts.append(dict(kind="segment_conflict", start=start, end=end,
                                  encodings=sorted({m[1] for m in local[winning_text]}),
                                  score_profile=f"{lang}/{enc}", bits_per_byte=round(score, 5),
                                  preview=safe_preview(winning_text), global_preview=safe_preview(whole_text),
                                  global_profile=f"{global_lang}/{global_enc}", global_bits_per_byte=round(global_score, 5),
                                  gain_bits_per_byte=round(gain, 5), runner_margin=round(separation, 5)))
    # Bound serialized output even for a file with many alternating regions.
    witnesses = []
    for region in sorted(conflicts, key=lambda w: -w["gain_bits_per_byte"]):
        if all(region["end"] <= w["start"] or region["start"] >= w["end"] for w in witnesses):
            witnesses.append(region)
        if len(witnesses) == 6:
            break
    return sorted(witnesses, key=lambda w: w["start"])


def analyze(data, profiles, *, margin=MIN_MARGIN, ceiling=MAX_BITS):
    if len(data) > LIMIT:
        raise ValueError(f"输入超过 {LIMIT} 字节")
    if not data:
        return result("review", "空输入")
    for enc, mark in BOMS:
        if data.startswith(mark):
            try:
                decoded = data.decode(enc)
            except UnicodeDecodeError as e:
                return result("review", f"BOM 后严格解码失败，字节 {e.start}")
            if not readable(decoded):
                return result("review", "BOM 译文含控制字符")
            return result("signature", "BOM 与全文严格解码一致",
                          groups=[dict(encodings=[enc], preview=safe_preview(decoded))],
                          evidence=[dict(start=0, end=len(mark), hex=mark.hex(" "))])
    if any(b in CONTROL for b in data):
        return result("review", "存在控制字节；可能是二进制、带转义编码或无 BOM 宽字符文本")
    if data.isascii():
        return result("equivalent", "纯 ASCII 范围，所有受测模型编码给出相同译文",
                      groups=[dict(encodings=sorted({p.enc for p in profiles}), preview=safe_preview(data.decode()))])
    decoded, excluded = {}, []
    for enc in sorted({p.enc for p in profiles}):
        try:
            val = data.decode(enc)
        except UnicodeDecodeError as e:
            excluded.append(dict(encoding=enc, reason="严格解码失败", start=e.start, end=e.end))
            continue
        if readable(val):
            decoded[enc] = val
        else:
            excluded.append(dict(encoding=enc, reason="译文含控制字符"))
    groups = defaultdict(list)
    for p in profiles:
        if p.enc in decoded:
            costs = list(p.bits(data))
            groups[decoded[p.enc]].append((sum(costs) / len(data), p.enc, p.lang, costs))
    if not groups:
        return result("review", "候选均无法产生可读译文", excluded=excluded)
    ranks = []
    for val, matches in groups.items():
        best, enc, lang, costs = min(matches, key=lambda r: r[:3])
        display = dict(encodings=sorted({m[1] for m in matches}), score_profile=f"{lang}/{enc}",
                       bits_per_byte=round(best, 5), preview=safe_preview(val))
        ranks.append((best, display, costs))
    ranks.sort(key=lambda r: r[0])
    best, first, costs = ranks[0]
    gap, evidence = None, []
    if len(ranks) > 1:
        gap = ranks[1][0] - best
        rivals = ranks[1][2]
        for i in range(0, len(data), WINDOW):
            end = min(i + WINDOW, len(data))
            evidence.append(dict(start=i, end=end, hex=data[i:end].hex(" "),
                                 advantage_bits=round(sum(rivals[i:end]) - sum(costs[i:end]), 4)))
        # Include the most contrary window when any window favors the runner-up.
        evidence.sort(key=lambda w: -w["advantage_bits"])
        opposite = evidence[-1]
        evidence = evidence[:3]
        if opposite["advantage_bits"] < 0 and opposite not in evidence:
            evidence.append(opposite)
    if len(data) < 12 or sum(b >= 128 for b in data) < 3:
        status, reason = "review", "区分性字节太少"
    elif best > ceiling:
        status, reason = "review", "最佳候选也超出模型熟悉范围"
    elif gap is not None and gap < margin:
        status, reason = "review", "两种不同译文的分差过小"
    elif len(first["encodings"]) > 1:
        status, reason = "equivalent", "领先译文对应多个编码标签"
    else:
        status, reason = "decided", "在受测候选中领先"
    global_status = status
    risks = region_risks(data, profiles, first["encodings"], ceiling)
    if risks:
        status = "review"
        reason = "字节分布信息量过低" if risks[0]["kind"] == "low_information" else "局部译文与整篇候选分歧"
    return result(status, reason, global_status=global_status,
                  groups=[r[1] for r in ranks], excluded=excluded, evidence=evidence,
                  risks=risks, margin=None if gap is None else round(gap, 5))
