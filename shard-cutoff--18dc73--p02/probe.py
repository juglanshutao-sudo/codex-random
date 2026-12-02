"""V0 two unread-oracle examples. Independent of ranking/search code."""
pages = [[(60, 9), (44, 7)], [(60, 2), (40, 3)], [(12, 0), (4, 1)]]
k = 1
full = sorted(sum(pages, []), key=lambda r: (-r[0], r[1]))[:k]
print("full winner =", full)
print("after first page incumbent =", pages[0][0], "unread score bounds =", [60, 12])
print("score greater than or equal would stop =", pages[0][0][0] >= 60)
print("strict score inequality would stop =", pages[0][0][0] > 60)
assert full == [(60, 2)] and pages[0][0] != full[0]
