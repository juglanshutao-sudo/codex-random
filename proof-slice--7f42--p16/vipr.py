"""Token reader and whole-certificate checker for completed VIPR 1.0/1.1."""
from dataclasses import dataclass
from fractions import Fraction as Q
import re

from calculus import Row, combine, split_ok


class Problem(Exception):
    def __init__(self, message, status='invalid', **context):
        self.report = dict(status=status, message=message, **context)
        super().__init__(message)


class Tokens:
    def __init__(self, stream):
        self.tokens = ((n, word) for n,line in enumerate(stream, 1) for word in line.split())
        self.item = next(self.tokens, None)
        self.line = 1

    def take(self):
        if self.item is None:
            self.fail('unexpected end of file')
        self.line, value = self.item
        self.item = next(self.tokens, None)
        return value

    def skip_line(self):
        number = self.item[0]
        while self.item and self.item[0] == number:
            self.take()

    def header_comments(self):
        while self.item and self.item[1] == '%':
            self.skip_line()

    def row_comments(self):
        while self.item and self.item[1].startswith('%'):
            self.skip_line()

    def derivation_annotation(self):
        if self.item and self.item[0] == self.line and self.item[1].startswith('%'):
            self.skip_line()

    def fail(self, msg, **kw):
        raise Problem(msg, line=self.line, **kw)

    def expect(self, *options):
        word = self.take()
        if word not in options:
            self.fail(f'expected {" or ".join(options)}, read {word!r}')
        return word

    def integer(self, minimum=0, token=None):
        word = self.take() if token is None else token
        if not re.fullmatch(r'-?[0-9]+', word):
            self.fail(f'expected integer, read {word!r}')
        try:
            i = int(word)
        except ValueError:
            self.fail('integer token exceeds the Python conversion limit',status='unsupported')
        if i < minimum:
            self.fail(f'expected integer >= {minimum}, read {i}')
        return i

    def index(self, size):
        i = self.integer()
        if i >= size:
            self.fail(f'index {i} outside [0,{size})')
        return i

    def number(self, token=None):
        word = self.take() if token is None else token
        if not re.fullmatch(r'[+-]?(?:[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)',word):
            self.fail(f'expected exact rational, read {word!r}')
        try:
            return Q(word)
        except (ValueError, ZeroDivisionError) as e:
            self.fail(f'invalid rational {word!r}: {e}')

    def pairs(self, size, count):
        result = {}
        for _ in range(count):
            i = self.index(size)
            if i in result:
                self.fail(f'duplicate sparse index {i}')
            result[i] = self.number()
        return result

    def vector(self, size, objective=None):
        k = self.take()
        if k == 'OBJ' and objective is not None:
            return objective
        if not re.fullmatch(r'[0-9]+', k):
            self.fail(f'expected sparse vector length, read {k!r}')
        return {i:v for i,v in self.pairs(size, self.integer(token=k)).items() if v}


@dataclass
class Step:
    rule: str
    refs: tuple
    weights: tuple
    last: int
    assumptions: frozenset


class Certificate:
    def __init__(self, stream, release=False):
        t = Tokens(stream)
        t.header_comments()
        t.expect('VER')
        self.version = t.take()
        if self.version not in ('1.0','1.1'):
            t.fail('supported VIPR versions are 1.0 and 1.1',status='unsupported')
        t.expect('VAR')
        n = t.integer()
        self.names = [t.take() for _ in range(n)]
        if len(set(self.names)) != n:
            t.fail('duplicate variable names')
        t.expect('INT')
        ints = [t.index(n) for _ in range(t.integer())]
        self.ints = set(ints)
        if len(self.ints) != len(ints):
            t.fail('duplicate integer variable')
        t.expect('OBJ')
        self.direction = t.expect('min','max')
        self.objective = t.vector(n)
        t.expect('CON')
        self.base, self.bounds = t.integer(), t.integer()
        if self.bounds > self.base:
            t.fail('bound count exceeds constraint count')
        self.rows, self.steps, self.labels = [], {}, {}
        for _ in range(self.base):
            self.row(t)
        t.expect('RTP')
        self.rtp = t.expect('range','infeas')
        self.lo = self.hi = None
        if self.rtp == 'range':
            low, high = t.take(), t.take()
            self.lo = None if low == '-inf' else t.number(low)
            self.hi = None if high == 'inf' else t.number(high)
            if self.lo is not None and self.hi is not None and self.lo > self.hi:
                t.fail('RTP interval is empty')
        self.solutions(t)
        t.expect('DER')
        self.count = t.integer()
        self.retired = {}
        expire = {}
        self.peak_live = 0
        end = self.base + self.count
        for i in range(self.base, end):
            self.derivation(t,i)
            self.peak_live = max(self.peak_live,len(self.steps))
            if release and i + 1 < end:
                last = self.steps[i].last
                if last >= 0:
                    expire.setdefault(max(i,last),[]).append(i)
                for j in expire.pop(i,()):
                    self.retired[j] = (self.rows[j].name,self.steps[j].last)
                    self.rows[j] = None
                    del self.steps[j]
        extra = t.item
        if extra:
            raise Problem(f'unexpected trailing token {extra[1]!r}',line=extra[0])
        self.verify_goal()

    def row(self,t):
        t.row_comments()
        name = t.take()
        if name in self.labels:
            t.fail(f'duplicate constraint name {name!r}')
        self.labels[name] = len(self.rows)
        row = Row(name,t.expect('G','L','E'),t.number(),t.vector(len(self.names),self.objective))
        self.rows.append(row)
        return row

    def solutions(self,t):
        t.expect('SOL')
        self.solution_count = t.integer()
        values = []
        for _ in range(self.solution_count):
            name = t.take()
            x = t.vector(len(self.names))
            if any(x.get(i,Q(0)).denominator != 1 for i in self.ints):
                t.fail(f'solution {name!r} violates integrality')
            def value(lhs):
                return sum((v*x.get(i,0) for i,v in lhs.items()), Q(0))
            for row in self.rows:
                if not row.satisfied(value(row.lhs)):
                    t.fail(f'solution {name!r} violates model row {row.name!r}')
            values.append(value(self.objective))
        if self.rtp == 'infeas' and values:
            t.fail('feasible solution contradicts claimed infeasibility')
        primal = self.hi if self.direction == 'min' else self.lo
        if primal is not None and not any(
                v <= primal if self.direction == 'min' else v >= primal for v in values):
            t.fail('no feasible solution witnesses the finite primal endpoint')

    def derivation(self,t,i):
        line = t.line
        try:
            row = self.row(t)
            line = t.line
            t.expect('{')
            rule = t.take()
            refs, weights = (), ()
            if rule in ('lin','rnd'):
                arg = t.take()
                if arg in ('incomplete','weak'):
                    t.fail(f'{rule} {arg} requires VIPR proof completion',status='incomplete')
                if not re.fullmatch(r'[0-9]+',arg):
                    t.fail(f'invalid premise count {arg!r}')
                pairs = t.pairs(i,t.integer(token=arg))
                refs, weights = tuple(pairs), tuple(pairs.values())
            elif rule == 'uns':
                refs = tuple(t.index(i) for _ in range(4))
            elif rule != 'asm':
                t.fail(f'unsupported derivation rule {rule!r}',status='unsupported')
            t.expect('}')
            last = t.integer(-1)
            t.derivation_annotation()
            for j in refs:
                if j in self.retired:
                    raise ValueError(f'premise #{j} was retired at #{self.retired[j][1]}')
                if j in self.steps and 0 <= self.steps[j].last < i:
                    raise ValueError(f'premise #{j} was retired at #{self.steps[j].last}')
            assumptions = self.replay(i,row,rule,refs,weights)
            self.steps[i] = Step(rule,refs,weights,last,assumptions)
        except ValueError as e:
            details = []
            for k,j in enumerate(refs):
                if j in self.retired:
                    name,expiry = self.retired[j]
                    premise = dict(index=j,name=name,retired_at=expiry)
                else:
                    premise = dict(index=j,name=self.rows[j].name,row=self.rows[j].describe())
                if weights:
                    premise['weight'] = str(weights[k])
                details.append(premise)
            raise Problem(str(e),line=line,index=i,name=row.name,rule=rule,
                          claimed=row.describe(),premises=details) from None
        except Problem as e:
            e.report['index'] = i
            if i < len(self.rows):
                e.report['name'] = self.rows[i].name
            raise

    def assumptions(self,i):
        return self.steps[i].assumptions if i in self.steps else frozenset()

    def replay(self,i,row,rule,refs,weights):
        if rule == 'asm':
            return frozenset([i])
        if rule == 'uns':
            a,left,b,right = refs
            if not split_ok(self.rows[left],self.rows[right],self.ints):
                raise ValueError('split must cover adjacent integer halfspaces over the same integral expression')
            if not self.rows[a].dominates(row) or not self.rows[b].dominates(row):
                raise ValueError('both branch conclusions must dominate the claim')
            return (self.assumptions(a)-{left}) | (self.assumptions(b)-{right})
        actual = combine(((self.rows[j],w) for j,w in zip(refs,weights)),rule=='rnd',self.ints)
        if not actual.dominates(row):
            raise ValueError('computed row does not dominate claim: ' + actual.describe())
        return frozenset().union(*(self.assumptions(j) for j in refs))

    def verify_goal(self):
        dual = self.lo if self.direction == 'min' else self.hi
        if self.rtp == 'range' and dual is None:
            return
        if not self.steps:
            raise Problem('finite dual bound or infeasibility needs a final DER row')
        i = len(self.rows)-1
        if self.assumptions(i):
            raise Problem('final row has undischarged assumptions',index=i,open=sorted(self.assumptions(i)))
        row = self.rows[i]
        if self.rtp == 'infeas':
            if not row.false():
                raise Problem('final row is not a contradiction',index=i,claimed=row.describe())
        elif not row.dominates(Row('', 'G' if self.direction=='min' else 'L',dual,self.objective)):
            raise Problem('final row does not prove the finite dual endpoint',index=i,claimed=row.describe())
