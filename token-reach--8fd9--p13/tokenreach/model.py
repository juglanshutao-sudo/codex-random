"""Validate the interchange model and compile sparse firing rules."""

from dataclasses import dataclass
import json


class Invalid(ValueError):
    """Invalid model, query or certificate."""


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid(f"JSON 键重复 {key!r}")
        result[key] = value
    return result


def parse_json(source):
    return json.loads(source, object_pairs_hook=unique_pairs)


def fields(value, required, optional, label):
    if not isinstance(value, dict):
        raise Invalid(f"{label} 需要 JSON 对象")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    if missing or extra:
        raise Invalid(f"{label} 字段有误，缺少 {sorted(missing)}，多余 {sorted(extra)}")


def identifier(value, label):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise Invalid(f"{label} 需要非空可打印名称")
    return value


def check_number(value, minimum, label):
    if type(value) is not int or value < minimum:
        raise Invalid(f"{label} 需要大于等于 {minimum} 的整数")
    return value


@dataclass(frozen=True)
class Rule:
    name: str
    pre: tuple
    changes: tuple


class Net:
    @classmethod
    def load(cls, data):
        fields(data, {"places", "initial", "transitions"}, {"name", "capacity"}, "网")
        if "name" in data:
            identifier(data["name"], "网名")
        if not isinstance(data["places"], list) or not data["places"]:
            raise Invalid("places 需要至少一个库所")
        self = cls()
        self.places = tuple(identifier(p, "库所") for p in data["places"])
        self.index = {p: i for i, p in enumerate(self.places)}
        if len(self.index) != len(self.places):
            raise Invalid("库所名称重复")
        capacities = self.vector(data.get("capacity", {}), "capacity")
        self.capacity = tuple(capacities[i] if p in data.get("capacity", {})
                              else None for i, p in enumerate(self.places))
        self.initial = self.marking(data["initial"], "initial")
        if not isinstance(data["transitions"], list):
            raise Invalid("transitions 需要数组")
        rules = []
        self.by_name = {}
        for item in data["transitions"]:
            fields(item, {"id", "take", "put"}, {}, "变迁")
            name = identifier(item["id"], "变迁")
            if name in self.by_name:
                raise Invalid(f"变迁名称重复 {name!r}")
            before = self.vector(item["take"], "take", 1)
            after = self.vector(item["put"], "put", 1)
            pre = tuple((i, n) for i, n in enumerate(before) if n)
            changes = tuple((i, b - a) for i, (a, b) in enumerate(zip(before, after)) if a != b)
            self.by_name[name] = len(rules)
            rules.append(Rule(name, pre, changes))
        self.rules = tuple(rules)
        self.data = data
        return self

    def vector(self, mapping, label, minimum=0):
        if not isinstance(mapping, dict):
            raise Invalid(f"{label} 需要库所到整数的对象")
        result = [0] * len(self.places)
        for name, value in mapping.items():
            if name not in self.index:
                raise Invalid(f"{label} 含未知库所 {name!r}")
            result[self.index[name]] = check_number(value, minimum, f"{label}.{name}")
        return tuple(result)

    def marking(self, mapping, label):
        result = self.vector(mapping, label)
        for i, cap in enumerate(self.capacity):
            if cap is not None and result[i] > cap:
                raise Invalid(f"{label}.{self.places[i]} 超出容量 {cap}")
        return result

    def fire(self, marking, index):
        rule = self.rules[index]
        if any(marking[i] < weight for i, weight in rule.pre):
            return None
        result = list(marking)
        for i, delta in rule.changes:
            result[i] += delta
            cap = self.capacity[i]
            if cap is not None and result[i] > cap:
                return None
        return tuple(result)
