#!/usr/bin/env python3
"""Issue and verify portable Interval Wire query certificates, without the generator."""
import argparse
from collections import deque
from contextlib import ExitStack
import hashlib
import json
import re
import shutil
import sys
import tempfile

MAX_EVENTS = 100000
MAX_VERTICES = 100000
MAX_SOURCE = 4 * 1024 * 1024
MAX_ROW = 8 * 1024 * 1024
MAX_REPORT = 160 * 1024 * 1024
MAX_GRAPH_WORK = 50000000
FORMAT = 'interval-wire/proof-1'

class Invalid(ValueError):
    pass

class Limit(Invalid):
    pass

def require(test, message):
    if not test:
        raise Invalid(message)

def unsigned(token, upper):
    require(token.isascii() and token.isdigit(), 'expected unsigned decimal integer')
    value = int(token.lstrip(b'0') or b'0')
    require(value <= upper, 'integer outside allowed range')
    return value

def read_history(stream):
    source = stream.read(MAX_SOURCE + 1)
    require(len(source) <= MAX_SOURCE, 'history exceeds 4 MiB')
    n = None
    events, live = [], set()
    for line_no, line in enumerate(source.split(b'\n'), 1):
        try:
            require(len(line) <= 4096, 'line exceeds 4096 bytes')
            fields = line.partition(b'#')[0].split()
            if not fields:
                continue
            op = fields[0]
            if n is None:
                require(op == b'vertices' and len(fields) == 2, 'expected vertices N')
                n = unsigned(fields[1], MAX_VERTICES)
                continue
            require(len(events) < MAX_EVENTS, 'more than 100000 events')
            if op == b'add' and len(fields) == 4:
                require(re.fullmatch(rb'[A-Za-z0-9_-]{1,32}', fields[1]), 'invalid edge ID')
                key = fields[1].decode('ascii')
                require(key not in live, 'edge ID already active')
                live.add(key)
                event = ('add', key, unsigned(fields[2], n-1), unsigned(fields[3], n-1))
            elif op == b'del' and len(fields) == 2:
                key = fields[1].decode('ascii')
                require(key in live, 'edge ID is not active')
                live.remove(key)
                event = ('del', key)
            elif op in (b'ask', b'path') and len(fields) == 3:
                event = (op.decode(), unsigned(fields[1], n-1), unsigned(fields[2], n-1))
            else:
                raise Invalid('unknown command or argument count')
            events.append(event)
        except (ValueError, UnicodeError) as error:
            raise Invalid(f'history line {line_no}: {error}') from error
    require(n is not None, 'missing vertices header')
    return n, events

def header(n, events):
    digest = hashlib.sha256()
    digest.update(f'vertices {n}\n'.encode())
    queries = lifetimes = 0
    for event in events:
        digest.update((' '.join(map(str, event)) + '\n').encode('ascii'))
        queries += event[0] in ('ask', 'path')
        lifetimes += event[0] == 'add'
    return dict(format=FORMAT, vertices=n, events=len(events), queries=queries,
                lifetimes=lifetimes, history_sha256=digest.hexdigest())

def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f'duplicate JSON key {key!r}')
        obj[key] = value
    return obj

class Records:
    def __init__(self, stream):
        self.stream, self.line, self.total = stream, 0, 0

    def next(self):
        raw = self.stream.readline(MAX_ROW + 1)
        if not raw:
            return None
        self.line += 1
        self.total += len(raw)
        require(len(raw) <= MAX_ROW and self.total <= MAX_REPORT, 'report exceeds byte limit')
        try:
            row = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_keys)
            require(isinstance(row, dict), 'expected JSON object')
            return row
        except (ValueError, RecursionError) as error:
            raise Invalid(f'report line {self.line}: {error}') from error

class Graph:
    """Forward updates on actual edges. Deleting the last parallel edge may split a group."""
    def __init__(self, n):
        self.live = {}
        self.adj = [{} for _ in range(n)]
        self.label = list(range(n))
        self.groups = {v: {v} for v in range(n)}
        self.serial = n
        self.work = 0

    def charge(self, amount):
        self.work += amount
        if self.work > MAX_GRAPH_WORK:
            raise Limit(f'checker reached its {MAX_GRAPH_WORK}-unit graph-work limit')

    def add(self, key, u, v, tick):
        self.live[key] = (tick, u, v)
        if u == v:
            return
        count = self.adj[u].get(v, 0) + 1
        self.adj[u][v] = self.adj[v][u] = count
        a, b = self.label[u], self.label[v]
        if a == b:
            return
        if len(self.groups[a]) < len(self.groups[b]):
            a, b = b, a
        moved = self.groups.pop(b)
        self.charge(len(moved))
        self.groups[a].update(moved)
        for vertex in moved:
            self.label[vertex] = a

    def delete(self, key):
        _, u, v = self.live.pop(key)
        if u == v:
            return
        count = self.adj[u][v] - 1
        if count:
            self.adj[u][v] = self.adj[v][u] = count
            return
        del self.adj[u][v], self.adj[v][u]
        # Alternate BFS frontiers. Exhaustion proves that side is a whole component.
        if len(self.adj[u]) > len(self.adj[v]):
            u, v = v, u
        fronts = [(deque([u]), {u}), (deque([v]), {v})]
        turn = 0
        while True:
            pending, reached = fronts[turn]
            other = fronts[1-turn][1]
            vertex = pending.popleft()
            self.charge(1 + len(self.adj[vertex]))
            for w in self.adj[vertex]:
                if w in other:
                    return
                if w not in reached:
                    reached.add(w)
                    pending.append(w)
            if not pending:
                break
            turn = 1 - turn
        old = self.groups[self.label[u]]
        self.charge(len(reached))
        old.difference_update(reached)
        self.groups[self.serial] = reached
        for vertex in reached:
            self.label[vertex] = self.serial
        self.serial += 1

def check_value(actual, expected, key):
    require(type(actual) is type(expected) and actual == expected, f'incorrect {key}')

def query(graph, tick, event, row):
    op, u, v = event
    require(row is not None, 'missing query')
    group = graph.groups[graph.label[u]]
    connected = v in group
    expected = dict(t=tick, query=op, u=u, v=v, connected=connected,
                    size_u=len(group), components=len(graph.groups), active=len(graph.live))
    keys = set(expected)
    for key, value in expected.items():
        check_value(row.get(key), value, key)
    if op == 'path' and connected:
        keys.add('path')
        steps = row.get('path')
        require(type(steps) is list and len(steps) < len(group), 'wrong path length or type')
        visited, cursor = {u}, u
        for step in steps:
            require(type(step) is dict and set(step) == {'id','add'}, 'invalid path step')
            key = step['id']
            require(type(key) is str and key in graph.live, 'inactive path edge')
            birth, a, b = graph.live[key]
            check_value(step['add'], birth, 'installation event')
            require(cursor in (a,b), 'path edge does not meet previous vertex')
            cursor = b if cursor == a else a
            require(cursor not in visited, 'path repeats vertex')
            visited.add(cursor)
        require(cursor == v, 'path ends at wrong vertex')
    elif op == 'path':
        keys.add('cut')
        cut = row.get('cut')
        require(type(cut) is list and len(cut) == len(group), 'wrong cut size or type')
        last = -1
        for x in cut:
            require(type(x) is int and x > last and x in group, 'wrong cut membership or order')
            last = x
    require(set(row) == keys, 'unexpected query fields')

def placements(events):
    # Cross-check the profiler's placement total from a disjoint dyadic cover.
    base = 1 << max(0, (len(events)-1).bit_length())
    starts = {}
    def count(begin, end):
        total = 0
        while begin < end:
            alignment = begin & -begin if begin else base
            span = min(alignment, 1 << ((end-begin).bit_length()-1))
            begin += span
            total += 1
        return total
    total = 0
    for tick, event in enumerate(events):
        if event[0] == 'add':
            starts[event[1]] = tick
        elif event[0] == 'del':
            total += count(starts.pop(event[1]), tick)
    return total + sum(count(begin, len(events)) for begin in starts.values())

def validate_summary(row, info, events):
    require(row is not None and set(row) == {'summary'}, 'missing or malformed summary')
    stats = row['summary']
    graph_keys = {'vertices','events','queries','lifetimes'}
    profile_keys = {'placements','merges','rollbacks','witness_work'}
    require(type(stats) is dict and set(stats) == graph_keys | profile_keys, 'invalid summary fields')
    for key in graph_keys:
        check_value(stats[key], info[key], key)
    for key in profile_keys:
        require(type(stats[key]) is int and stats[key] >= 0, f'invalid {key}')
    check_value(stats['placements'], placements(events), 'placements')
    require(stats['merges'] == stats['rollbacks'] <= stats['placements'], 'unbalanced merge accounting')
    witness_queries = sum(e[0] == 'path' for e in events)
    require(witness_queries <= stats['witness_work'] <= (2000000 if witness_queries else 0),
            'invalid witness-work accounting')

def encoded(obj):
    return (json.dumps(obj, separators=(',', ':'), ensure_ascii=True) + '\n').encode()

def run(args):
    issuing = args.command == 'issue'
    with ExitStack() as stack:
        n, events = read_history(stack.enter_context(open(args.history, 'rb')))
        records = Records(stack.enter_context(open(args.records, 'rb')))
        supplied = None
        if not issuing:
            supplied = records.next()
            require(supplied is not None, 'empty proof')
            end = supplied.get('events')
            require(type(end) is int and 0 <= end <= len(events), 'invalid history length')
            require(args.prefix or end == len(events), 'history has a suffix; use --prefix explicitly')
            events = events[:end]
        info = header(n, events)
        if supplied is not None:
            require(set(supplied) == set(info), 'incorrect certificate header fields')
            for key, value in info.items():
                check_value(supplied[key], value, 'history SHA-256' if key == 'history_sha256' else key)
        graph = Graph(n)
        output = None
        if issuing:
            output = stack.enter_context(tempfile.SpooledTemporaryFile(max_size=1024*1024))
            output.write(encoded(info))
        for tick, event in enumerate(events):
            if event[0] == 'add':
                graph.add(*event[1:], tick)
            elif event[0] == 'del':
                graph.delete(event[1])
            else:
                try:
                    row = records.next()
                    query(graph, tick, event, row)
                except Invalid as error:
                    raise Invalid(f't={tick}: {error}') from error
                if output is not None:
                    output.write(encoded(row))
        if issuing:
            validate_summary(records.next(), info, events)
        require(records.next() is None, 'unexpected extra record')
        if output is not None:
            output.seek(0)
            shutil.copyfileobj(output, sys.stdout.buffer)
        else:
            print(json.dumps(dict(status='verified', events=len(events), queries=info['queries'],
                                  history_sha256=info['history_sha256'], graph_work=graph.work)))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for command, help_text in [('issue', 'validate a raw report and emit a portable proof'),
                               ('verify', 'verify a proof against its source history')]:
        p = sub.add_parser(command, help=help_text)
        p.add_argument('history')
        p.add_argument('records', metavar='REPORT' if command == 'issue' else 'PROOF')
        if command == 'verify':
            p.add_argument('--prefix', action='store_true', help='allow a longer valid source history')
    args = parser.parse_args()
    try:
        run(args)
    except Limit as error:
        print(error, file=sys.stderr)
        return 3
    except (Invalid, OSError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
