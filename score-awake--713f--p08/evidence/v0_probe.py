"""先验证两个容易混淆的控制状态，使用小节序号简化输入。"""
def probe(kind):
    pos, visit, returned = 1, 1, False
    result = []
    while 1 <= pos <= (4 if kind == "volta" else 5):
        if len(result) > 16:
            raise AssertionError("runaway")
        if kind == "volta" and pos == 3 and visit == 2:
            pos = 4
        result.append(pos)
        if kind == "volta" and pos == 3:
            visit, pos = 2, 1
        elif kind == "coda" and pos == 4 and not returned:
            returned, pos = True, 2
        elif kind == "coda" and pos == 3 and returned:
            pos = 5
        else:
            pos += 1
    return result

for case, expected in [("volta", [1,2,3,1,2,4]), ("coda", [1,2,3,4,2,3,5])]:
    result = probe(case)
    assert result == expected
    print(case, result)
