"""V0. Can a two-response join deadlock under the smallest event model?"""
import itertools
import json

requires = {
    "举指": set(), "杯落": {"举指"}, "票落": {"举指"},
    "平掌": {"杯落", "票落"}, "捏沿": {"平掌"}, "松手": {"捏沿"},
}
orders = []
for order in itertools.permutations(requires):
    if all(requires[event] <= set(order[:index]) for index, event in enumerate(order)):
        orders.append(order)
assert len(orders) == 2 and all(order[-1] == "松手" for order in orders)
print(json.dumps({"试排类型": "离散事件，不含真人", "候选全排列": 720, "可达完整次序": orders}, ensure_ascii=False, indent=2))
