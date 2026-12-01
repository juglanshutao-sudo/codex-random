"""First feasibility probe: read both routes and locate the same units."""
for title, lines in [
    ("退信·轴句", [["信该退回去了"], ["我已经不相信"], ["这条街还认得你的名字"]]),
    ("针脚·手与针", [["母亲","教","我"],["一针","挨着","一针"],["她","看着","我"]])
]:
    front = [list(row) for row in lines]
    back = [list(reversed(row)) for row in reversed(lines)]
    assert [list(reversed(row)) for row in reversed(back)] == front
    print(title, f"{len(lines)} rows / {sum(map(len, lines))} units")
    for seq in (front, back):
        print(" / ".join("".join(row) for row in seq))
