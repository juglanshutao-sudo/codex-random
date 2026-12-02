#!/usr/bin/env python3
"""Compare alignments of UTF-8 text and replay source-bound patches."""
import argparse
from bisect import bisect_left
from collections import Counter
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile


METHODS = ('anchor', 'full', 'sequence')
SCHEMA = 'anchor-diff/1'


@dataclass
class Work:
    dp_cells: int = 0
    peak_row_width: int = 0
    anchors: int = 0

    def visit(self, count, budget):
        self.dp_cells += count
        if self.dp_cells > budget:
            raise ValueError(f'DP work exceeds --max-cells {budget} for one method')


def anchors(a, b):
    counts_a, counts_b = Counter(a), Counter(b)
    unique_b = {line: j for j, line in enumerate(b) if counts_b[line] == 1}
    pairs = [(i, unique_b[line]) for i, line in enumerate(a)
             if counts_a[line] == 1 and line in unique_b]
    tails, ends, parent = [], [], []
    for index, (_, j) in enumerate(pairs):
        length = bisect_left(tails, j)
        parent.append(ends[length-1] if length else -1)
        if length == len(tails):
            tails.append(j)
            ends.append(index)
        else:
            tails[length], ends[length] = j, index
    chain = []
    index = ends[-1] if ends else -1
    while index >= 0:
        chain.append(pairs[index])
        index = parent[index]
    return chain[::-1]


def score_row(a, a_indices, b, b_indices, work, budget):
    width = len(b_indices)
    work.visit(len(a_indices) * width, budget)
    work.peak_row_width = max(work.peak_row_width, width + 1)
    row = [0] * (width + 1)
    for i in a_indices:
        diag = 0
        for col, j in enumerate(b_indices, start=1):
            above = row[col]
            row[col] = diag + 1 if a[i] == b[j] else max(row[col-1], above)
            diag = above
    return row


def exact_gap(a, lo, hi, b, left, right, work, budget, matches):
    # Bisect the longer dimension. Store only the two frontier score rows.
    swapped = hi - lo < right - left
    if swapped:
        a, b, lo, hi, left, right = b, a, left, right, lo, hi

    def split(start, end, first, stop):
        if start == end or first == stop:
            return
        if end - start == 1 or stop - first == 1:
            for i in range(start, end):
                for j in range(first, stop):
                    work.visit(1, budget)
                    if a[i] == b[j]:
                        matches.append((j,i) if swapped else (i,j))
                        return
            return
        mid = (start + end) // 2
        forward = score_row(a, range(start, mid), b, range(first, stop), work, budget)
        backward = score_row(a, range(end-1, mid-1, -1), b, range(stop-1, first-1, -1), work, budget)
        width = stop - first
        cut = first + max(range(width+1), key=lambda j: forward[j] + backward[width-j])
        del forward, backward
        split(start, mid, first, cut)
        split(mid, end, cut, stop)
    split(lo, hi, left, right)


def align(a, b, method, budget):
    work = Work()
    matches = []
    if method == 'sequence':
        blocks = SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
        for i, j, size in blocks:
            matches.extend((i+k, j+k) for k in range(size))
        return matches, None
    if method not in ('anchor','full'):
        raise ValueError(f'Unknown method {method}')
    pinned = anchors(a,b) if method == 'anchor' else []
    work.anchors = len(pinned)
    i = j = 0
    for x, y in pinned:
        exact_gap(a,i,x,b,j,y,work,budget,matches)
        matches.append((x,y))
        i,j = x+1,y+1
    exact_gap(a,i,len(a),b,j,len(b),work,budget,matches)
    return matches, asdict(work)


def digest(lines):
    h = sha256()
    for line in lines:
        h.update(line.encode('utf-8'))
    return h.hexdigest()


def patch_for(a,b,matches):
    ops = []
    i = j = 0
    for x,y in [*matches, (len(a),len(b))]:
        if x > i:
            ops.append(['delete', x-i])
        if y > j:
            ops.append(['insert', b[j:y]])
        if x < len(a):
            if ops and ops[-1][0] == 'keep':
                ops[-1][1] += 1
            else:
                ops.append(['keep',1])
        i,j = x+1,y+1
    return ops


def replay(source, report, method):
    if not isinstance(report,dict) or report.get('schema') != SCHEMA:
        raise ValueError('Unsupported report schema')
    if digest(source) != report.get('source_sha256'):
        raise ValueError('Source SHA-256 mismatch')
    try:
        ops = report['methods'][method]['ops']
    except (KeyError, TypeError) as exc:
        raise ValueError(f'Missing {method} patch') from exc
    if not isinstance(ops,list):
        raise ValueError('Expected patch operation list')
    result = []
    cursor = 0
    for op in ops:
        if not isinstance(op,list) or len(op) != 2:
            raise ValueError('Malformed patch operation')
        kind,value = op
        if kind == 'insert' and isinstance(value,list) and value and all(isinstance(x,str) for x in value):
            result.extend(value)
        elif kind in ('delete','keep') and type(value) is int and 0 < value <= len(source)-cursor:
            if kind == 'keep':
                result.extend(source[cursor:cursor+value])
            cursor += value
        else:
            raise ValueError('Invalid patch operation or count')
    if cursor != len(source) or digest(result) != report.get('target_sha256'):
        raise ValueError('Source consumption or target SHA-256 mismatch')
    return result


def compare(a,b,methods=METHODS,budget=20_000_000):
    report = dict(schema=SCHEMA, source_sha256=digest(a), target_sha256=digest(b),
                  source_lines=len(a), target_lines=len(b), methods={})
    for name in methods:
        matches,work = align(a,b,name,budget)
        result = dict(edits=len(a)+len(b)-2*len(matches), work=work, ops=patch_for(a,b,matches))
        report['methods'][name] = result
        if replay(a,report,name) != b:
            raise ValueError(f'Internal replay verification failed for {name}')
    if 'full' in report['methods']:
        optimum = report['methods']['full']['edits']
        for result in report['methods'].values():
            result['extra_edits'] = result['edits'] - optimum
    return report


def read_lines(path):
    # newline='' preserves CR, LF and CRLF, including missing final terminator.
    with path.open(encoding='utf-8',newline='') as stream:
        return stream.readlines()


def write_atomic(path, data):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temp = Path(stream.name)
            stream.write(data)
        os.replace(temp,path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    cmp = sub.add_parser('compare',help='Compare methods and certify each patch')
    cmp.add_argument('source', type=Path)
    cmp.add_argument('target', type=Path)
    cmp.add_argument('-o','--output',type=Path,help='JSON report (default stdout)')
    cmp.add_argument('--method', choices=('all',*METHODS), default='all')
    cmp.add_argument('--max-cells',type=int,default=20_000_000,help='Per-method DP visit budget (default 20000000)')
    app = sub.add_parser('replay',help='Apply a certified patch to its source')
    app.add_argument('source', type=Path)
    app.add_argument('report',type=Path)
    app.add_argument('--method', choices=METHODS, default='anchor')
    app.add_argument('-o','--output',type=Path,required=True)
    args = parser.parse_args()
    try:
        if args.command == 'compare':
            if args.max_cells < 0:
                raise ValueError('--max-cells must be nonnegative')
            methods = METHODS if args.method == 'all' else [args.method]
            report = compare(read_lines(args.source),read_lines(args.target),methods,args.max_cells)
            data = (json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
        else:
            report = json.loads(args.report.read_text(encoding='utf-8'))
            result = replay(read_lines(args.source),report,args.method)
            data = ''.join(result).encode('utf-8')
        if args.output:
            write_atomic(args.output,data)
        else:
            sys.stdout.buffer.write(data)
    except (ValueError,OSError) as exc:
        parser.exit(2,f'anchor-diff: {exc}\n')


if __name__ == '__main__':
    main()
