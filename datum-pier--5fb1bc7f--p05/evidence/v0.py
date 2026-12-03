"""独立毫米整数算例，用作 V1 十进制运算的交叉校核。"""
marks = [(3972, 2378), (5013, 3418)]
observed = [low - high for low, high in marks]
sheet = 1595
api = 3416 - 1822
assert observed == [1594, 1595]
assert [v - sheet for v in observed] == [-1, 0]
assert 2000 - sheet == 405 and 405 + sheet == 2000
assert abs(3972 - 2398 - sheet) > 2
print('标石差/mm', observed, '出版表/mm', sheet, 'MDAPI/mm', api)
print('闭合差/mm', [v - sheet for v in observed], '往返/mm', [2000, 405, 2000])
print('改抄标石 MHW 为 2398 mm 后，闭合残差/mm', 3972 - 2398 - sheet)
