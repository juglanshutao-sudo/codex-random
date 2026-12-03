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

    def replay_prefix(self, source, tokens, lookahead, step_limit=1024, expected_stack=None):
        """Stop immediately before consulting ACTION at the requested source."""
        if source < 0 or source >= len(self.states):
            raise InputError("unknown canonical source state")
        if lookahead not in self.g.tokens and lookahead != END:
            raise InputError("undeclared lookahead")
        if set(tokens) - self.g.tokens:
            raise InputError("undeclared token in replay prefix")
        if step_limit < 0:
            raise InputError("step budget must be nonnegative")
        stack, pos, steps = [0], 0, []
        while True:
            state = stack[-1]
            current = tokens[pos] if pos < len(tokens) else lookahead
            if pos == len(tokens) and state == source and (expected_stack is None or stack == expected_stack):
                status = "verified"
                break
            cell = self.canonical[state].get(current, {})
            if not cell:
                status = "no_action"
                break
            if len(cell) > 1:
                status = "earlier_conflict"
                break
            (act, v), = cell
            if act == "accept" or (act == "shift" and pos == len(tokens)):
                status = "target_missed"
                break
            if len(steps) == step_limit:
                status = "step_budget"
                break
            steps.append(dict(state=state, position=pos, lookahead=current, kind=act, value=v))
            if act == "shift":
                stack.append(v)
                pos += 1
            else:
                lhs, rhs = self.g.rules[v]
                if rhs:
                    del stack[-len(rhs):]
                stack.append(self.edges[stack[-1]][lhs])
        return dict(status=status, source=source, prefix=list(tokens), lookahead=lookahead,
                    position=pos, stack=stack, steps=steps,
                    endpoint_actions=[dict(kind=k, value=v) for k,v in sorted(self.canonical[state].get(current, {}))])

    def bounded_yields(self, limit):
        # Missing = unproductive. Saturated cost = productive but too long.
        costs = {t:1 for t in self.g.tokens}
        words = {t:(t,) for t in self.g.tokens}
        changed = True
        while changed:
            changed = False
            for lhs, rhs in self.g.rules[1:]:
                if any(s not in costs for s in rhs):
                    continue
                cost = min(limit + 1, sum(costs[s] for s in rhs))
                if lhs in costs and costs[lhs] <= cost:
                    continue
                costs[lhs] = cost
                if cost <= limit:
                    words[lhs] = tuple(t for s in rhs for t in words[s])
                changed = True
        return costs, words

    def attach_contexts(self, conflicts, token_limit, step_limit):
        if min(token_limit, step_limit) < 0:
            raise InputError("witness budgets must be nonnegative")
        if not any(conflicts.values()):
            return
        # Canonical states are numbered by BFS with sorted outgoing symbols.
        parent = {0:None}
        for sid, row in enumerate(self.edges):
            for sym, dest in row.items():
                parent.setdefault(dest, (sid, sym))
        costs, words = self.bounded_yields(token_limit)
        cache = {}
        for cells in conflicts.values():
            for c in cells:
                contexts = []
                action_ids = defaultdict(set)
                for i, action in enumerate(c["actions"]):
                    for sid, *_ in action["sources"]:
                        action_ids[sid].add(i)
                for sid in sorted(action_ids):
                    key = (sid, c["token"])
                    if key not in cache:
                        states, symbols = [sid], []
                        while parent[states[-1]] is not None:
                            prev, sym = parent[states[-1]]
                            states.append(prev)
                            symbols.append(sym)
                        states.reverse()
                        symbols.reverse()
                        dead = sorted(set(symbols) - costs.keys())
                        if dead:
                            replay = dict(status="unproductive_path", symbols=dead)
                        elif sum(costs[s] for s in symbols) > token_limit:
                            replay = dict(status="token_budget", limit=token_limit)
                        else:
                            candidate = [t for s in symbols for t in words[s]]
                            replay = self.replay_prefix(sid, candidate, c["token"], step_limit, states)
                        cache[key] = dict(source=sid, symbols=symbols, canonical_states=states,
                                          lalr_states=[self.merge[s] for s in states], replay=replay)
                    contexts.append(dict(cache[key], actions=sorted(action_ids[sid])))
                c["contexts"] = contexts

    def report(self, detailed=False, token_limit=64, step_limit=1024):
        report = dict(rules=self.g.rules, nullable=sorted(self.g.nullable),
                    first={s:sorted(self.g.first[s]) for s in sorted(self.g.by_lhs)},
                    canonical_states=len(self.states), lalr_states=len(self.members), items=self.total_items,
                    groups=[dict(state=i, members=ids, kernel=kernel(self.states[ids[0]])) for i,ids in enumerate(self.members)],
                    conflicts={mode:self.conflicts(mode) for mode in ("canonical", "lalr")})
        self.attach_contexts(report["conflicts"], token_limit, step_limit)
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
            for ctx in c["contexts"]:
                print(f"    actions {ctx['actions']} from canonical {ctx['source']}")
                print("      grammar-symbol path:", " ".join(ctx["symbols"]) or "ε")
                print("      canonical states:", ctx["canonical_states"], "| lalr states:", ctx["lalr_states"])
                replay = ctx["replay"]
                if replay["status"] == "verified":
                    print("      verified token prefix:", " ".join(replay["prefix"]) or "ε",
                          "| next (unconsumed):", c["token"])
                else:
                    status = replay["status"]
                    if status == "unproductive_path":
                        detail = "symbols: " + ", ".join(replay["symbols"])
                    elif status == "token_budget":
                        detail = f"limit {replay['limit']}"
                    else:
                        detail = f"position {replay['position']}, canonical state {replay['stack'][-1]}"
                    print(f"      token prefix unverified: {status} ({detail})")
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
    ap.add_argument("--max-witness-tokens", type=int, default=64)
    ap.add_argument("--max-witness-steps", type=int, default=1024)
    ap.add_argument("--replay-source", type=int, help="replay a prefix to a canonical state")
    ap.add_argument("--lookahead", help="unconsumed next token for --replay-source")
    args = ap.parse_args()
    try:
        m = Machine(Grammar(json.loads(args.grammar.read_text(encoding='utf-8'))), args.max_states, args.max_items)
        if min(args.max_witness_tokens, args.max_witness_steps) < 0:
            raise InputError("witness budgets must be nonnegative")
        if args.replay_source is not None:
            if args.lookahead is None or args.tokens is None:
                raise InputError("--replay-source requires --lookahead and --tokens")
            if len(args.tokens) > args.max_witness_tokens:
                raise BudgetError("incomplete replay: token budget exceeded")
            replay = m.replay_prefix(args.replay_source, args.tokens, args.lookahead, args.max_witness_steps)
            print(json.dumps(replay, ensure_ascii=False, indent=2))
            if replay["status"] == "step_budget":
                return 3
            return 0 if replay["status"] == "verified" else 1
        if args.lookahead is not None:
            raise InputError("--lookahead requires --replay-source")
        doc = m.report(detailed=args.json, token_limit=args.max_witness_tokens, step_limit=args.max_witness_steps)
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
