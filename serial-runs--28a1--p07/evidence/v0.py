"""独立实验：字段状态和后一段中断是否能分别复现规范示例？"""
from pathlib import Path
import xml.etree.ElementTree as ET

record = ET.parse(Path(__file__).resolve().parents[1] / "examples/loc-break.xml")
fields = record.findall(".//{*}datafield[@tag='863']")
get = lambda node, key: node.findtext(f"{{*}}subfield[@code='{key}']")
assert [get(f, "8") for f in fields] == ["1.1", "1.2", "1.3"]
left, right = fields[1:]
assert left.get("ind2") == "4" and get(left, "w") == "g"
first = int(get(left, "a").split("-")[-1]) + 1
last = int(get(right, "a").split("-")[0]) - 1
assert (get(left, "a"), first, last) == ("8-9", 10, 11)
print("输入 LOC-BREAK（规范实例）；字段 1.2 的第二指示符 4 → 8-9 未出版")
print(f"该字段 $w=g，后一字段从 12 开始 → 馆缺 {first}-{last}")
tokens = ["2.1", "1.10", "1.2"]
order = sorted(tokens, key=lambda value: tuple(map(int, value.split("."))))
assert order == ["1.2", "1.10", "2.1"] and sorted(tokens) != order
print("字典序", sorted(tokens), "；数值序", order)
print("PASS：两个判据均吻合手算。")
