"""Screen-coordinate differences between two validated archived proofs."""
from itertools import zip_longest

ONES = tuple(bin(i).count("1") for i in range(256))


def compare(before, after, old_bits, new_bits):
    if before["screen"] != after["screen"]:
        raise ValueError(f"屏幕尺寸不同：{before['screen']} 与 {after['screen']}")
    w, h = before["screen"]
    stride = (w + 7) // 8
    delta = bytearray(len(old_bits))
    added = removed = 0
    left, top, right, bottom = w, h, 0, 0
    for index, (old, new) in enumerate(zip(old_bits, new_bits)):
        change = old ^ new
        if not change:
            continue
        delta[index] = change
        added += ONES[new & change]
        removed += ONES[old & change]
        y, byte_x = divmod(index, stride)
        left = min(left, 8*byte_x + 8 - change.bit_length())
        right = max(right, 8*byte_x + 9 - (change & -change).bit_length())
        top = min(top, y)
        bottom = max(bottom, y+1)
    box = [left, top, right, bottom] if added or removed else None
    print(f"变化 {added+removed} px（点亮 +{added}，熄灭 −{removed}），范围 {box}")
    print(f"用字覆盖 {before['covered']}/{before['chars']} → {after['covered']}/{after['chars']}")
    regression = False
    old_missing, new_missing = before["missing"], after["missing"]
    for code in sorted(old_missing.keys() | new_missing.keys()):
        a, b = old_missing.get(code, 0), new_missing.get(code, 0)
        if a != b:
            print(f"缺字 {code}  {a} → {b} 次")
            regression |= b > a
    old_clips = [line["clipped"] for line in before["lines"]]
    new_clips = [line["clipped"] for line in after["lines"]]
    print(f"逐行裁切合计 {sum(old_clips)} → {sum(new_clips)} px")
    for i, (a, b) in enumerate(zip_longest(old_clips, new_clips, fillvalue=0), 1):
        if a != b:
            print(f"L{i} 裁切 {a} → {b} px")
            regression |= b > a
    print("出现新增缺字次数或同行裁切增量" if regression else "未发现新增缺字次数或同行裁切增量")
    return bytes(delta), regression
