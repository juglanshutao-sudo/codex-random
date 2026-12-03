"""枚举两份同类型票的交接，同时执行两种验收。"""
from itertools import product
import json

inventory = {"red": "Ticket", "blue": "Ticket"}
observations = []
for left, right in product(inventory, repeat=2):
    matched_types = all(inventory[name] == "Ticket" for name in (left, right))
    disjoint = {left}.isdisjoint({right})
    covered = {left, right} == set(inventory)
    observations.append({"left": left, "right": right, "type_only": matched_types,
                         "disjoint": disjoint, "covered": covered,
                         "certified": matched_types and disjoint and covered})
print(json.dumps(observations, ensure_ascii=False, indent=2))
