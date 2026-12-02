"""钟位记号。转换表索引的是位置，数值不代表正在敲的钟号。"""
import re

BELLS = "1234567890ET"


def permutation(mark, stage):
    if type(stage) is not int or not 3 <= stage <= len(BELLS):
        raise ValueError("stage 须为 3–12 的整数")
    if mark in ("x", "X", "-"):
        if stage % 2:
            raise ValueError(f"{stage} 钟无法全交叉，请指定留位")
        places = []
    else:
        if not mark or any(ch not in BELLS[:stage] for ch in mark):
            raise ValueError(f"钟位 {mark!r} 超出 {stage} 钟范围")
        places = [BELLS.index(ch) + 1 for ch in mark]
        if places != sorted(set(places)):
            raise ValueError(f"{mark!r} 中的留位须按位次递增且各异")
        if places[0] % 2 == 0:
            places.insert(0, 1)
        if (stage - places[-1]) % 2:
            places.append(stage)
    moves = list(range(stage))
    last = 0
    for fixed in [*places, stage + 1]:
        free = fixed - last - 1
        if free % 2:
            raise ValueError(f"{mark!r} 在 {last} 与 {fixed} 之间无法成对换位")
        for i in range(last, fixed - 1, 2):
            moves[i], moves[i + 1] = i + 1, i
        last = fixed
    return tuple(moves)


def tokens(part):
    part = part.strip()
    if not part or re.search(r"^\.|\.$|\.\s*\.", part):
        raise ValueError("记号含空的变换")
    result = []
    for field in re.split(r"[.\s]+", part):
        pieces = re.findall(r"[0-9ET]+|[Xx-]", field)
        if "".join(pieces) != field:
            raise ValueError(f"无法识别钟位记号 {field!r}")
        result.extend("x" if p in ("x", "X", "-") else p for p in pieces)
    return result


def compile_lead(pn, stage):
    if not isinstance(pn, str) or len(pn) > 8192:
        raise ValueError("方法记号须为最多 8192 字符的字符串")
    pn = pn.strip()
    if pn.startswith("&") and "," in pn:
        pn = pn[1:]
    if "," in pn:
        parts = pn.split(",")
        if len(parts) != 2:
            raise ValueError("镜像记号须恰有一个逗号")
        half, end = map(tokens, parts)
        if len(end) != 1:
            raise ValueError("逗号后须恰有一个 lead-end 变换")
        marks = half + half[-2::-1] + end
    else:
        marks = tokens(pn)
    return [(mark, permutation(mark, stage)) for mark in marks]


def apply(row, moves):
    return "".join(row[i] for i in moves)
