"""Immutable leaf-oriented AVL piece tree. Coordinates count Unicode scalars."""
from bisect import bisect_left
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Source:
    text: str
    lf: tuple


@dataclass(frozen=True, slots=True)
class Node:
    size: int
    breaks: int
    height: int
    pieces: int
    left: object = None
    right: object = None
    src: Source | None = None
    start: int = 0


def integer(value, limit):
    if type(value) is not int or not 0 <= value <= limit:
        raise ValueError(f"expected integer between 0 and {limit}")
    return value


def leaf(src, start, end):
    if start == end:
        return None
    breaks = bisect_left(src.lf, end) - bisect_left(src.lf, start)
    return Node(end-start, breaks, 1, 1, src=src, start=start)


def source(text):
    if not isinstance(text, str):
        raise ValueError("expected text string")
    text.encode('utf8')
    return leaf(Source(text, tuple(i for i,c in enumerate(text) if c == '\n')), 0, len(text))


def pair(a, b):
    return Node(a.size+b.size, a.breaks+b.breaks, max(a.height,b.height)+1,
                a.pieces+b.pieces, a, b)


def balance(a, b):
    if a.height > b.height+1:
        l, r = a.left, a.right
        if l.height >= r.height:
            return pair(l, pair(r,b))
        return pair(pair(l,r.left), pair(r.right,b))
    if b.height > a.height+1:
        l, r = b.left, b.right
        if r.height >= l.height:
            return pair(pair(a,l),r)
        return pair(pair(a,l.left),pair(l.right,r))
    return pair(a,b)


def join(a, b):
    if not a or not b:
        return a or b
    if a.height > b.height+1:
        return balance(a.left, join(a.right,b))
    if b.height > a.height+1:
        return balance(join(a,b.left), b.right)
    return pair(a,b)


def split(root, i):
    if i == 0:
        return None, root
    if i == root.size:
        return root, None
    if root.src:
        cut = root.start+i
        return leaf(root.src,root.start,cut), leaf(root.src,cut,root.start+root.size)
    if i < root.left.size:
        a,b = split(root.left,i)
        return a,join(b,root.right)
    a,b = split(root.right,i-root.left.size)
    return join(root.left,a),b


def chunks(n):
    if n and n.src:
        yield n.src.text[n.start:n.start+n.size]
    elif n:
        yield from chunks(n.left)
        yield from chunks(n.right)


def newline(n, k):
    """Scalar offset of zero-based LF ordinal."""
    base = 0
    while not n.src:
        if k < n.left.breaks:
            n = n.left
        else:
            base += n.left.size
            k -= n.left.breaks
            n = n.right
    return base+n.src.lf[bisect_left(n.src.lf,n.start)+k]-n.start


def position(root, at):
    n = root
    line = 0
    i = integer(at, n.size if n else 0)
    while n and not n.src:
        if i < n.left.size:
            n = n.left
        else:
            i -= n.left.size
            line += n.left.breaks
            n = n.right
    if n:
        line += bisect_left(n.src.lf,n.start+i)-bisect_left(n.src.lf,n.start)
    return [line, at-(newline(root,line-1)+1 if line else 0)]


def offset(n,line,column):
    end = n.size if n else 0
    count = n.breaks if n else 0
    integer(line,count)
    start = newline(n,line-1)+1 if line else 0
    if line < count:
        end = newline(n,line)
    return start+integer(column,end-start)


# Bound the amount of old text copied on one keystroke. Unchanged versions
# retain their source and newlines, including the pre-compaction leaf.
TYPING_BLOCK = 64


def append_piece(left, added):
    if not left or not added or added.size >= TYPING_BLOCK:
        return join(left, added)
    tail = left
    while not tail.src:
        tail = tail.right
    if tail.size + added.size > TYPING_BLOCK:
        return join(left, added)
    prefix, _ = split(left, left.size-tail.size)
    text = tail.src.text[tail.start:tail.start+tail.size] + added.src.text
    return join(prefix, source(text))


class History:
    def __init__(self, text):
        self.roots = [source(text)]
        self.parents = [None]
        self.head = 0

    def checkout(self, version):
        self.head = integer(version,len(self.roots)-1)
        return self.head

    def edit(self,start,end,text):
        n = self.roots[self.head]
        size = n.size if n else 0
        integer(end,size)
        integer(start,end)
        added = source(text)
        left,tail = split(n,start)
        _,right = split(tail,end-start)
        self.roots.append(join(append_piece(left,added),right))
        self.parents.append(self.head)
        self.head = len(self.roots)-1
        return self.head

    def graph(self):
        return [dict(id=i,parent=self.parents[i],size=n.size if n else 0,
                     lines=1+(n.breaks if n else 0),pieces=n.pieces if n else 0,
                     height=n.height if n else 0) for i,n in enumerate(self.roots)]
