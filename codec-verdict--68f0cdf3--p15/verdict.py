"""Group identical Unicode outcomes before comparing any two hypotheses."""
import codecs
import unicodedata
from collections import defaultdict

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
    return result(status, reason, groups=[r[1] for r in ranks], excluded=excluded, evidence=evidence,
                  margin=None if gap is None else round(gap, 5))
