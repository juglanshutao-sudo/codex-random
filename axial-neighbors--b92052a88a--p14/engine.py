"""Deterministic, single-module axial context grammars."""
from dataclasses import dataclass

MAX_WORD = 4096
MAX_RULES = 128
MAX_STEPS = 32


class InputError(ValueError):
    pass


def pair_brackets(word, label):
    if not isinstance(word, str) or len(word) > MAX_WORD:
        raise InputError(f"{label} must be a string of at most {MAX_WORD} characters")
    stack, pairs = [], {}
    for i, char in enumerate(word):
        if not 33 <= ord(char) <= 126:
            raise InputError(f"{label}[{i}]: expected a printable non-space ASCII character")
        if char == "[":
            stack.append(i)
        elif char == "]":
            if not stack:
                raise InputError(f"{label}[{i}]: unmatched closing bracket")
            j = stack.pop()
            pairs[i], pairs[j] = j, i
    if stack:
        raise InputError(f"{label}[{stack[-1]}]: unmatched opening bracket")
    return pairs


def fields(obj, required, allowed, label):
    if not isinstance(obj, dict) or not required <= obj.keys() or obj.keys() - allowed:
        raise InputError(f"{label}: required keys {sorted(required)}, allowed keys {sorted(allowed)}")


def symbol(value):
    return isinstance(value, str) and len(value) == 1 and 33 <= ord(value) <= 126 and value not in "[]"


def checked_steps(n):
    if type(n) is not int or not 0 <= n <= MAX_STEPS:
        raise InputError(f"steps must be an integer in 0..{MAX_STEPS}")
    return n


class Grammar:
    def __init__(self, data):
        fields(data, {"axiom", "rules"}, {"axiom", "rules", "ignore"}, "grammar")
        pair_brackets(data["axiom"], "axiom")
        self.axiom = data["axiom"]
        ignore = data.get("ignore", "+-")
        if not isinstance(ignore, str) or not all(map(symbol, ignore)):
            raise InputError("ignore must be a string of non-bracket module symbols")
        self.ignore = frozenset(ignore)
        rules = data["rules"]
        if not isinstance(rules, list) or len(rules) > MAX_RULES:
            raise InputError(f"rules must be an array with at most {MAX_RULES} entries")
        self.by_center = {}
        names = set()
        for idx, rule in enumerate(rules):
            label = f"rules[{idx}]"
            fields(rule, {"id", "from", "to"}, {"id", "from", "to", "left", "right"}, label)
            name = rule["id"]
            if (not isinstance(name, str) or not name.isascii() or not 1 <= len(name) <= 64
                    or not all(c.isalnum() or c in "_-" for c in name) or name in names):
                raise InputError(f"{label}.id must be a unique ASCII identifier (letters, digits, _, -; 1..64)")
            names.add(name)
            for key in ("from", "left", "right"):
                if key in rule and not symbol(rule[key]):
                    raise InputError(f"{label}.{key} must be one module")
                if key in ("left", "right") and rule.get(key) in self.ignore:
                    raise InputError(f"{label}.{key} is ignored during neighbor lookup")
            pair_brackets(rule["to"], label + ".to")
            self.by_center.setdefault(rule["from"], []).append(rule)


class Index:
    """At each input boundary cache the nearest visible module in both directions."""
    def __init__(self, word, ignored):
        self.word, self.ignored = word, ignored
        self.mate = pair_brackets(word, "generation")
        self.prev, self.follow = [None] * (len(word) + 1), [None] * (len(word) + 1)
        self.flat_prev = self.prev.copy()
        self.flat_follow = self.follow.copy()
        for i, char in enumerate(word):
            self.flat_prev[i+1] = self.flat_prev[i] if char in ignored or char in "[]" else i
            if char == "]":
                self.prev[i+1] = self.prev[self.mate[i]]
            elif char == "[" or char in ignored:
                self.prev[i+1] = self.prev[i]
            else:
                self.prev[i+1] = i
        for i in reversed(range(len(word))):
            char = word[i]
            self.flat_follow[i] = self.flat_follow[i+1] if char in ignored or char in "[]" else i
            if char == "[":
                self.follow[i] = self.follow[self.mate[i]+1]
            elif char in ignored:
                self.follow[i] = self.follow[i+1]
            elif char != "]":
                self.follow[i] = i

    def trail(self, position, direction):
        """List half-open source intervals, ordered by travel, for one selected position."""
        i, word = position + direction, self.word
        visits = []
        while 0 <= i < len(word):
            char = word[i]
            if (direction == 1 and char == "[") or (direction == -1 and char == "]"):
                j = self.mate[i]
                visits.append(("skip branch", min(i, j), max(i, j) + 1))
                i = j + direction
            elif direction == -1 and char == "[":
                visits.append(("ascend", i, i + 1))
                i -= 1
            elif char in self.ignored:
                visits.append(("ignore", i, i + 1))
                i += direction
            else:
                visits.append(("axis tip" if char == "]" else "neighbor", i, i + 1))
                return visits
        return visits + [("word edge", 0 if direction < 0 else len(word), 0 if direction < 0 else len(word))]


def candidates(grammar, index, pos):
    word = index.word
    left, right = index.prev[pos], index.follow[pos + 1]
    seen = {"left": None if left is None else word[left], "right": None if right is None else word[right]}
    for rule in grammar.by_center.get(word[pos], ()):
        fails = [key for key in ("left", "right") if key in rule and rule[key] != seen[key]]
        yield rule, fails


@dataclass
class Step:
    index: Index
    new: str
    # Each old offset owns an interval of zero or more emitted characters.
    rows: list


def rewrite(grammar, old):
    index = Index(old, grammar.ignore)
    parts, rows, length = [], [], 0
    for i, char in enumerate(old):
        winner = next((rule for rule, fails in candidates(grammar, index, i) if not fails), None)
        emitted = char if winner is None else winner["to"]
        end = length + len(emitted)
        if end > MAX_WORD:
            raise InputError(f"next generation exceeds {MAX_WORD} characters at old offset {i}")
        rows.append((None if winner is None else winner["id"], length, end))
        parts.append(emitted)
        length = end
    return Step(index, "".join(parts), rows)


def run(grammar, steps):
    words = [grammar.axiom]
    for _ in range(checked_steps(steps)):
        words.append(rewrite(grammar, words[-1]).new)
    return words
