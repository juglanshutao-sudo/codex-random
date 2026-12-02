"""Compile ASCII lexical rules with Thompson construction and subset construction."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations


ALL = (1 << 128) - 1
MAX_RULES = 64
MAX_PATTERN = 512
MAX_DEPTH = 40
MAX_NFA = 2048
MAX_DFA = 1024
MAX_INPUT = 1_048_576
MAX_SCAN_STEPS = 8_000_000


class MillError(Exception):
    def __init__(self, code, message, **location):
        super().__init__(message)
        self.detail = {"code": code, "message": message, **location}


@dataclass(frozen=True)
class Rule:
    name: str
    pattern: str
    skip: bool = False


class NFA:
    def __init__(self):
        self.epsilon = []
        self.edges = []
        self.state()

    def state(self):
        if len(self.edges) >= MAX_NFA:
            raise MillError("nfa_limit", f"Rule set exceeds {MAX_NFA} NFA states")
        self.epsilon.append([])
        self.edges.append([])
        return len(self.edges) - 1

    def closure(self, seeds):
        result = set(seeds)
        work = list(result)
        while work:
            for target in self.epsilon[work.pop()]:
                if target not in result:
                    result.add(target)
                    work.append(target)
        return frozenset(result)


class Pattern:
    """Recursive descent; each expression returns its NFA entry and exit."""
    def __init__(self, nfa, rule):
        self.nfa = nfa
        self.rule = rule
        self.s = rule.pattern
        self.i = 0

    def fail(self, message, pos=None):
        raise MillError("pattern_syntax", message, rule=self.rule.name,
                        pattern_offset=self.i if pos is None else pos)

    def peek(self):
        return self.s[self.i:self.i + 1]

    def take(self):
        c = self.peek()
        self.i += bool(c)
        return c

    def parse(self):
        pair = self.choice(0)
        if self.peek():
            self.fail("Unexpected closing parenthesis")
        return pair

    def choice(self, depth):
        branches = [self.sequence(depth)]
        while self.peek() == "|":
            self.take()
            branches.append(self.sequence(depth))
        if len(branches) == 1:
            return branches[0]
        start, end = self.nfa.state(), self.nfa.state()
        for left, right in branches:
            self.nfa.epsilon[start].append(left)
            self.nfa.epsilon[right].append(end)
        return start, end

    def sequence(self, depth):
        if self.peek() in ("", "|", ")"):
            self.fail("Expected an expression")
        start, tail = self.repeat(depth)
        while self.peek() not in ("", "|", ")"):
            left, right = self.repeat(depth)
            self.nfa.epsilon[tail].append(left)
            tail = right
        return start, tail

    def repeat(self, depth):
        left, right = self.atom(depth)
        op = self.peek()
        if op not in ("*", "+", "?"):
            return left, right
        self.take()
        start, end = self.nfa.state(), self.nfa.state()
        self.nfa.epsilon[start].append(left)
        self.nfa.epsilon[right].append(end)
        if op in ("*", "?"):
            self.nfa.epsilon[start].append(end)
        if op in ("*", "+"):
            self.nfa.epsilon[right].append(left)
        return start, end

    def atom(self, depth):
        pos = self.i
        c = self.take()
        if c == "(":
            if depth == MAX_DEPTH:
                self.fail(f"Groups exceed depth {MAX_DEPTH}", pos)
            pair = self.choice(depth + 1)
            if self.take() != ")":
                self.fail("Unclosed group", pos)
            return pair
        if c == "[":
            mask = self.charclass()
        elif c == ".":
            mask = ALL ^ (1 << 10)
        elif c == "\\":
            mask = 1 << self.escaped()
        elif c in "*+?^${}]":
            self.fail(f"Unexpected or unsupported operator {c!r}", pos)
        else:
            mask = 1 << ord(c)
        start, end = self.nfa.state(), self.nfa.state()
        self.nfa.edges[start].append((mask, end))
        return start, end

    def escaped(self):
        pos = self.i - 1
        c = self.take()
        if c == "x":
            pair = self.s[self.i:self.i + 2]
            if (len(pair) != 2 or any(x not in "0123456789abcdefABCDEF" for x in pair)
                    or int(pair, 16) >= 128):
                self.fail("Expected an ASCII hex escape from 00 through 7F", pos)
            self.i += 2
            return int(pair, 16)
        if c in ("n", "r", "t"):
            return {"n": 10, "r": 13, "t": 9}[c]
        if c and c in r"\.*+?|()[]^$-{}":
            return ord(c)
        self.fail("Unknown or incomplete escape", pos)

    def class_character(self):
        c = self.take()
        if c == "\\":
            return self.escaped()
        if not c or c == "]":
            self.fail("Missing class character")
        return ord(c)

    def charclass(self):
        start = self.i - 1
        negate = self.peek() == "^"
        if negate:
            self.take()
        mask = 0
        while self.peek() and self.peek() != "]":
            lo = hi = self.class_character()
            if self.peek() == "-" and self.s[self.i + 1:self.i + 2] not in ("]", ""):
                self.take()
                hi = self.class_character()
                if lo > hi:
                    self.fail("Descending class range")
            mask |= ((1 << (hi - lo + 1)) - 1) << lo
        if self.take() != "]" or not mask:
            self.fail("Empty or unclosed character class", start)
        mask = ALL ^ mask if negate else mask
        if not mask:
            self.fail("Character class has no ASCII members", start)
        return mask


def alphabet(nfa):
    """Partition ASCII by the set of consuming NFA edges each byte can take."""
    classes = [ALL]
    masks = sorted({mask for row in nfa.edges for mask, _ in row})
    for mask in masks:
        classes = [bits for old in classes for bits in (old & mask, old & ~mask) if bits]
    members = [tuple(i for i in range(128) if mask & (1 << i)) for mask in classes]
    return sorted(members)


class Machine:
    def __init__(self, rules):
        if not isinstance(rules, (list, tuple)) or not 1 <= len(rules) <= MAX_RULES:
            raise MillError("spec", f"Supply 1 to {MAX_RULES} rules in priority order")
        self.rules = tuple(rules)
        nfa = NFA()
        finals = {}
        names = set()
        for index, rule in enumerate(rules):
            if not isinstance(rule, Rule):
                raise MillError("spec", "Expected a Rule", index=index)
            if (not isinstance(rule.name, str) or not rule.name.isascii()
                    or not rule.name.isidentifier() or rule.name in names):
                raise MillError("spec", "Expected a unique ASCII identifier", index=index)
            names.add(rule.name)
            if type(rule.skip) is not bool:
                raise MillError("spec", "skip must be boolean", rule=rule.name)
            if (not isinstance(rule.pattern, str) or not rule.pattern.isascii()
                    or len(rule.pattern) > MAX_PATTERN):
                raise MillError("spec", f"Expected an ASCII pattern of 1 to {MAX_PATTERN} characters",
                                rule=rule.name)
            left, right = Pattern(nfa, rule).parse()
            if right in nfa.closure([left]):
                raise MillError("nullable", "Rule can match zero bytes", rule=rule.name)
            nfa.epsilon[0].append(left)
            finals[right] = index

        self.classes = alphabet(nfa)
        self.columns = {code: i for i, group in enumerate(self.classes) for code in group}
        self.nfa_size = len(nfa.edges)
        self.transitions = []
        self.accepts = []
        self.parents = [None]
        subsets = [nfa.closure([0])]
        state_ids = {subsets[0]: 0}
        # BFS and sorted representatives make first discovery a shortest,
        # ASCII-lexicographically first path from the start state.
        columns_by_mask = {mask: [i for i, group in enumerate(self.classes) if mask & 1 << group[0]]
                           for edges in nfa.edges for mask, _ in edges}
        for state, active in enumerate(subsets):
            self.accepts.append(sorted(finals[s] for s in active if s in finals))
            moved = defaultdict(set)
            for s in active:
                for mask, end in nfa.edges[s]:
                    for column in columns_by_mask[mask]:
                        moved[column].add(end)
            row = [-1] * len(self.classes)
            for column, seeds in sorted(moved.items()):
                target = nfa.closure(seeds)
                if target not in state_ids:
                    if len(subsets) >= MAX_DFA:
                        raise MillError("dfa_limit", f"Rule set exceeds {MAX_DFA} DFA states")
                    state_ids[target] = len(subsets)
                    subsets.append(target)
                    self.parents.append((state, self.classes[column][0]))
                row[column] = state_ids[target]
            self.transitions.append(row)

    def witness(self, state):
        rev = []
        while state:
            state, code = self.parents[state]
            rev.append(chr(code))
        return "".join(reversed(rev))

    def inspect(self):
        wins = {}
        losses = {}
        conflicts = {}
        for state, accept in enumerate(self.accepts):
            if not accept:
                continue
            wins.setdefault(accept[0], state)
            for r in accept[1:]:
                losses.setdefault(r, state)
            for pair in combinations(accept, 2):
                conflicts.setdefault(pair, state)
        return {
            "nfa_states": self.nfa_size, "dfa_states": len(self.transitions),
            "alphabet_classes": len(self.classes),
            "rules": [
                {"name": r.name, "priority": i, "skip": r.skip,
                 "status": "shadowed" if i not in wins else "selectable",
                 "win": self.witness(wins[i]) if i in wins else None,
                 "loss": self.witness(losses[i]) if i in losses else None}
                for i, r in enumerate(self.rules)],
            "conflicts": [
                {"pair": [self.rules[i].name, self.rules[j].name],
                 "input": self.witness(s), "state": s,
                 "winner": self.rules[self.accepts[s][0]].name,
                 "accepts": [self.rules[k].name for k in self.accepts[s]]}
                for (i, j), s in sorted(conflicts.items())]}

    def scan(self, source, *, show_skipped=False):
        if not isinstance(source, str) or len(source) > MAX_INPUT:
            raise MillError("input_limit", f"Expected text of at most {MAX_INPUT} characters")
        if not source.isascii() and source:
            pos = next(i for i, c in enumerate(source) if ord(c) >= 128)
            raise MillError("input_alphabet", "Input must be ASCII", offset=pos)
        tokens = []
        start = steps = 0
        while start < len(source):
            state = 0
            last = None
            cursor = start
            while cursor < len(source):
                steps += 1
                if steps > MAX_SCAN_STEPS:
                    raise MillError("scan_limit", "Transition budget exhausted", offset=start)
                state = self.transitions[state][self.columns[ord(source[cursor])]]
                if state == -1:
                    break
                cursor += 1
                if self.accepts[state]:
                    last = (cursor, self.accepts[state][0])
            if last is None:
                raise MillError("unmatched", "No rule matches at token start", offset=start,
                                looked_to=cursor, character=source[start])
            end, index = last
            rule = self.rules[index]
            if show_skipped or not rule.skip:
                tokens.append({"rule": rule.name, "text": source[start:end], "start": start,
                               "end": end, "skip": rule.skip})
            start = end
        return tokens
