"""最小反例：同一个 i 跨三个因子，前两项乘完时仍由第三项引用。"""
x, y, z = (2, 3), (5, 7), (11, 13)
reference = sum(a*b*c for a, b, c in zip(x, y, z))
premature = sum(a*b for a, b in zip(x, y)) * sum(z)
partial = [a*b for a, b in zip(x, y)]
retained = sum(p*c for p, c in zip(partial, z))
print(f"i,i,i->   direct={reference}   early_elimination={premature}")
print(f"retain i: {partial}   final={retained}")
assert retained == reference == 383 and premature == 744
