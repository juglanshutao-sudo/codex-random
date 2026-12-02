"""V0: two independent paper stencils. Run without the application."""
import json

words = "我 看见 船 我 等 船 。".split()
left = {0, 1, 2, 6}
right = {3, 4, 2, 6}
read = lambda ids: "".join(w for i, w in enumerate(words) if i in ids)
common = sorted(left & right)
surface_baseline = sorted({words[i] for i in left} & {words[i] for i in right})
assert common == [2, 6] and read(common) == "船。"
assert "我" in surface_baseline
# Two rectangular cutouts, each 24 by 9 mm, on a 30 x 15 mm pitch.
def mask(ids):
    return {(x, y) for i in ids for x in range(i % 6 * 30 + 3, i % 6 * 30 + 27)
            for y in range(i // 6 * 15 + 3, i // 6 * 15 + 12)}
assert mask(left) & mask(right) == mask(common)
print(json.dumps(dict(tokens=words, a=sorted(left), b=sorted(right), overlap=common,
                      shared=read(common), wrong_surface_baseline=surface_baseline,
                      overlap_area_mm2=len(mask(common)), physical_test="未实印"), ensure_ascii=False, indent=2))
