"""Prototype: can a receipt retain the material trace of each transfer?"""
import itertools
import json
import sys

objects = ["木线轴", "铜顶针", "半张纸样"]
traces = [
    ["候场服的红扣眼", "饼干盒上的红活结"],
    ["站台班表的月牙印", "瓷碗底下的三声响"],
    ["新围裙的斜口袋", "窗帘底下的斜口袋"],
]
result = []
for path in itertools.product(range(2), repeat=3):
    receipt = [traces[i][decision] for i, decision in enumerate(path)]
    recovered = [traces[i].index(line) for i, line in enumerate(receipt)]
    assert recovered == list(path)
    result.append(dict(path=path, receipt=receipt))
assert len({tuple(x['receipt']) for x in result}) == 8
json.dump(dict(generic_receipts=1, material_receipts=8, routes=result), sys.stdout, ensure_ascii=False, indent=2)
print()
