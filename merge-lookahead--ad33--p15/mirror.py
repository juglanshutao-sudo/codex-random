#!/usr/bin/env python3
"""Small canonical LR(1)/LALR(1) analyzer. Internally items are (rule, dot, lookahead)."""
import argparse
import json
import sys
from collections import defaultdict, deque
from itertools import combinations
from pathlib import Path

END = "$"
AUG = "@"


class InputError(ValueError):
    pass


class BudgetError(Exception):
    pass


def symbol(x):
    return isinstance(x, str) and bool(x) and not any(c.isspace() for c in x) and x not in (END, AUG)


class Grammar:
    def __init__(self, data):
        if not isinstance(data, dict) or set(data) != {"start", "tokens", "rules"}:
            raise InputError("grammar requires exactly start, tokens, rules")
        tokens, rules, start = data["tokens"], data["rules"], data["start"]
        if not isinstance(tokens, list) or not all(map(symbol, tokens)) or len(set(tokens)) != len(tokens):
            raise InputError("invalid or duplicate terminal")
        if not isinstance(rules, list) or not rules or not symbol(start):
            raise InputError("missing productions or invalid start")
        self.rules = [(AUG, (start,))]
        self.by_lhs = defaultdict(list)
        for i, pair in enumerate(rules, 1):
            if not isinstance(pair, list) or len(pair) != 2:
                raise InputError(f"invalid rule {i}")
            lhs, rhs = pair
            if not symbol(lhs) or not isinstance(rhs, list) or not all(map(symbol, rhs)):
                raise InputError(f"invalid symbols in rule {i}")
            self.rules.append((lhs, tuple(rhs)))
            self.by_lhs[lhs].append(i)
        self.tokens = set(tokens)
        self.start = start
        nonterms = set(self.by_lhs)
        if start not in nonterms or nonterms & self.tokens:
            raise InputError("start must be a nonterminal and symbols must have one kind")
        for i, (_, rhs) in enumerate(self.rules):
            unknown = set(rhs) - self.tokens - nonterms
            if unknown:
                raise InputError(f"undeclared in rule {i}: {sorted(unknown)}")
        self.first = {s: {s} for s in [*tokens, END]}
        self.first.update({s: set() for s in nonterms})
        self.nullable = set()
        while True:
            changed = False
            for lhs, rhs in self.rules[1:]:
                terms, nullable = self.prefix(rhs)
                if terms - self.first[lhs]:
                    self.first[lhs].update(terms)
                    changed = True
                if nullable and lhs not in self.nullable:
                    self.nullable.add(lhs)
                    changed = True
            if not changed:
                break

    def prefix(self, seq):
        result = set()
        for sym in seq:
            result.update(self.first[sym])
            if sym not in self.nullable:
                return result, False
        return result, True


def kernel(items):
    return tuple(sorted({(r, d) for r, d, _ in items if r == 0 or d > 0}))


class Machine:
    def __init__(self, grammar, max_states=1000, max_items=100000):
        self.g = grammar
        self.max_states = max_states
        self.max_items = max_items
        self.last_complete = -1
        self.total_items = 0
        if min(max_states, max_items) < 1:
            raise InputError("budgets must be positive")
        self.states = []
        self.edges = []
        known = {}

        def intern(seed):
            items = self.closure(seed)
            if items not in known:
                if len(known) >= max_states:
                    self.exhausted("state")
                if self.total_items + len(items) > max_items:
                    self.exhausted("item")
                known[items] = len(self.states)
                self.states.append(items)
                self.total_items += len(items)
            return known[items]

        intern({(0, 0, END)})
        for i, items in enumerate(self.states):
            groups = defaultdict(set)
            for r, d, look in items:
                rhs = self.g.rules[r][1]
                if d < len(rhs):
                    groups[rhs[d]].add((r, d + 1, look))
            self.edges.append({s: intern(groups[s]) for s in sorted(groups)})
            self.last_complete = i

        groups = {}
        self.merge = []
        self.members = []
        for i, items in enumerate(self.states):
            key = kernel(items)
            if key not in groups:
                groups[key] = len(groups)
                self.members.append([])
            self.merge.append(groups[key])
            self.members[groups[key]].append(i)
        self.canonical = self.table(False)
        self.lalr = self.table(True)
        self.merged_edges = []
        for ids in self.members:
            edges = {}
            for i in ids:
                for sym, target in self.edges[i].items():
                    dest = self.merge[target]
                    if edges.setdefault(sym, dest) != dest:
                        raise ValueError(f"inconsistent merged transition for {sym!r}")
            self.merged_edges.append(edges)

    def exhausted(self, which):
        raise BudgetError(f"incomplete analysis: {which} budget exceeded; last fully expanded canonical state={self.last_complete}; stored states={len(self.states)}, items={self.total_items}")

    def closure(self, seed):
        seen = set(seed)
        todo = deque(sorted(seed))
        while todo:
            r, dot, look = todo.popleft()
            rhs = self.g.rules[r][1]
            if dot == len(rhs) or rhs[dot] not in self.g.by_lhs:
                continue
            looks, _ = self.g.prefix(rhs[dot + 1:] + (look,))
            for prod in self.g.by_lhs[rhs[dot]]:
                for terminal in sorted(looks):
                    item = (prod, 0, terminal)
                    if item not in seen:
                        seen.add(item)
                        if len(seen) > self.max_items:
                            self.exhausted("item")
                        todo.append(item)
        return frozenset(seen)

    def table(self, merged):
        # Keep original state and original LR(1) item on every normalized action.
        count = len(self.members) if merged else len(self.states)
        table = [defaultdict(lambda: defaultdict(set)) for _ in range(count)]
        for i, items in enumerate(self.states):
            row = table[self.merge[i] if merged else i]
            for r, d, look in items:
                rhs = self.g.rules[r][1]
                if d == len(rhs):
                    token = look
                    act = ("reduce", r) if r else ("accept", 0)
                else:
                    token = rhs[d]
                    if token not in self.g.tokens:
                        continue
                    dest = self.edges[i][token]
                    act = ("shift", self.merge[dest] if merged else dest)
                row[token][act].add((i, r, d, look))
        return table

    def conflicts(self, mode):
        table = self.canonical if mode == "canonical" else self.lalr
        result = []
        for i, row in enumerate(table):
            for token in sorted(row):
                cell = row[token]
                if len(cell) < 2:
                    continue
                actions = sorted(cell)
                origins = [{x[0] for x in cell[a]} for a in actions]
                pairs = []
                for a, b in combinations(range(len(actions)), 2):
                    common = sorted(origins[a] & origins[b])
                    pairs.append(dict(actions=[a, b], cause="canonical" if common else "merge", shared=common))
                result.append(dict(state=i, token=token, kernel=kernel(self.states[i if mode == "canonical" else self.members[i][0]]),
                                   actions=[dict(kind=a[0], value=a[1], sources=sorted(cell[a])) for a in actions], pairs=pairs))
        return result

    def parse(self, tokens, mode, step_limit=100000):
        if mode not in ("canonical", "lalr"):
            raise InputError("invalid parser mode")
        if self.conflicts(mode):
            raise InputError(f"{mode} table has unresolved conflicts")
        if set(tokens) - self.g.tokens:
            raise InputError(f"unknown input token: {sorted(set(tokens) - self.g.tokens)}")
        stream = [*tokens, END]
        table = self.canonical if mode == "canonical" else self.lalr
        edges = self.edges if mode == "canonical" else self.merged_edges
        stack, pos, trace = [0], 0, []
        for _ in range(step_limit):
            state, tok = stack[-1], stream[pos]
            cell = table[state].get(tok)
            if not cell:
                return dict(accepted=False, position=pos, state=state, found=tok, expected=sorted(table[state]), reductions=trace)
            (act, value), = cell
            if act == "accept":
                return dict(accepted=True, reductions=trace)
            if act == "shift":
                stack.append(value)
                pos += 1
            else:
                lhs, rhs = self.g.rules[value]
                if rhs:
                    del stack[-len(rhs):]
                stack.append(edges[stack[-1]][lhs])
                trace.append(value)
        raise BudgetError("incomplete parse: action step limit exceeded")

    def report(self, detailed=False):
        report = dict(rules=self.g.rules, nullable=sorted(self.g.nullable),
                    first={s:sorted(self.g.first[s]) for s in sorted(self.g.by_lhs)},
                    canonical_states=len(self.states), lalr_states=len(self.members), items=self.total_items,
                    groups=[dict(state=i, members=ids, kernel=kernel(self.states[ids[0]])) for i,ids in enumerate(self.members)],
                    conflicts={mode:self.conflicts(mode) for mode in ("canonical", "lalr")})
        if detailed:
            report["states"] = {}
            for mode, table, edges in (("canonical", self.canonical, self.edges),
                                       ("lalr", self.lalr, self.merged_edges)):
                states = []
                for i, row in enumerate(table):
                    members = [i] if mode == "canonical" else self.members[i]
                    origins = defaultdict(list)
                    for source in members:
                        for item in self.states[source]:
                            origins[item].append(source)
                    states.append(dict(
                        state=i, goto_and_shift=edges[i],
                        items=[dict(rule=r, dot=d, lookahead=t, sources=origins[r,d,t])
                               for r,d,t in sorted(origins)],
                        actions={t:[dict(kind=k, value=v, sources=sorted(row[t][k,v]))
                                    for k,v in sorted(row[t])] for t in sorted(row)}))
                report["states"][mode] = states
        return report


def item_text(rules, r, d):
    lhs, rhs = rules[r]
    return f"r{r} {lhs} → " + " ".join([*rhs[:d], "•", *rhs[d:]])


def display(doc):
    print(f"canonical {doc['canonical_states']} states | lalr {doc['lalr_states']} states | {doc['items']} LR(1) items")
    for mode, conflicts in doc['conflicts'].items():
        print(f"{mode}: {len(conflicts)} conflict cells")
        for c in conflicts:
            print(f"  state {c['state']} on {c['token']} | " + " / ".join(item_text(doc['rules'], *item) for item in c['kernel']))
            for i, a in enumerate(c['actions']):
                print(f"    [{i}] {a['kind']} {a['value']}")
                for s,r,d,t in a['sources']:
                    print(f"      canonical {s}: {item_text(doc['rules'], r, d)}, {t}")
            for pair in c['pairs']:
                print(f"    pair {pair['actions']} → {pair['cause']}; common canonical states {pair['shared']}")
    if 'parse' in doc:
        p = doc['parse']
        print("accepted" if p['accepted'] else f"rejected at {p['position']} on {p['found']} (state {p['state']}); expected {p['expected']}")
        print("reductions:", " ".join(str(r) for r in p['reductions']) or "∅")
        for r in p['reductions']:
            lhs, rhs = doc['rules'][r]
            print(f"  r{r} {lhs} → {' '.join(rhs) or 'ε'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("grammar", type=Path)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--mode", choices=("canonical", "lalr"), default="lalr")
    ap.add_argument("--tokens", nargs=argparse.REMAINDER, help="parse a token stream; supply no tokens for the empty word")
    ap.add_argument("--max-states", type=int, default=1000)
    ap.add_argument("--max-items", type=int, default=100000)
    args = ap.parse_args()
    try:
        m = Machine(Grammar(json.loads(args.grammar.read_text(encoding='utf-8'))), args.max_states, args.max_items)
        doc = m.report(detailed=args.json)
        if args.tokens is not None:
            doc['parse'] = m.parse(args.tokens, args.mode)
        if args.json:
            print(json.dumps(doc, ensure_ascii=False, indent=2))
        else:
            display(doc)
        return int('parse' in doc and not doc['parse']['accepted'])
    except (OSError, UnicodeError, json.JSONDecodeError, InputError) as exc:
        print(exc, file=sys.stderr)
        return 2
    except BudgetError as exc:
        print(exc, file=sys.stderr)
        return 3


if __name__ == '__main__':
    sys.exit(main())
