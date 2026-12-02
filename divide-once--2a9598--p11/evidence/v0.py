"""最小见证。只计算 NYU 三件物品例中最容易被百分比舍入抹去的最后一步。"""
from fractions import Fraction

bob, carol = 6 + 67, 61
order = sorted([(Fraction(67, 34), "B"), (Fraction(6, 5), "A")])
assert [name for _, name in order] == ["A", "B"]
print("比值顺序", order[0][1], order[0][0], order[1][1], order[1][0])
bob -= 6
carol += 5
assert (bob, carol) == (67, 66)
move = Fraction(bob - carol, 67 + 34)
print("移交 A 后", bob, carol, "；再移交 B", move)
bob -= move * 67
carol += move * 34
assert bob == carol == Fraction(6700, 101)
print("终账", bob, carol)
