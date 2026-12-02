"""A single-file copy-on-write ordered tree with alternating root pages (POSIX)."""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
import fcntl
import os
from pathlib import Path
import tempfile

from format_pages import (
    PAGE, FANOUT, KEY_LIMIT, VALUE_LIMIT, Corrupt, decode_node, encode_node,
    read_root, root_image, write_at,
)


@dataclass(frozen=True)
class Node:
    leaf: bool
    items: tuple


def utf8(text, limit, label):
    if not isinstance(text, str):
        raise ValueError(f"{label} must be a string")
    data = text.encode("utf-8")
    if len(data) > limit or (label == "key" and not data):
        raise ValueError(f"{label} length outside allowed range (UTF-8, maximum {limit})")
    return data


def sync_directory(path):
    directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def create(path):
    """Publish a fully initialized inode without overwriting an existing database."""
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".page-vault-") as tmp:
        fd = tmp.fileno()
        os.ftruncate(fd, 2 * PAGE)
        write_at(fd, root_image(0, 0, 0), 0)
        os.fsync(fd)
        os.link(tmp.name, path)
        sync_directory(path.parent)


class Vault:
    def __init__(self, path, writable=False):
        self.writable = writable
        self.fd = os.open(path, os.O_RDWR if writable else os.O_RDONLY)
        try:
            lock = fcntl.LOCK_EX if writable else fcntl.LOCK_SH
            fcntl.flock(self.fd, lock | fcntl.LOCK_NB)
            self._recover()
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        if self.fd is not None:
            fd, self.fd = self.fd, None
            os.close(fd)

    def _node(self, ref):
        if isinstance(ref, Node):
            return ref
        return Node(*decode_node(os.pread(self.fd, PAGE, ref * PAGE), ref))

    def _inspect(self, root, count):
        visited = set()

        def walk(index, depth):
            if index in visited or depth > 64:
                raise Corrupt("child reused or depth exceeds address space")
            visited.add(index)
            node = self._node(index)
            if node.leaf:
                return node.items[0][0], node.items[-1][0], len(node.items), depth
            first, last, total, leaf_depth = None, None, 0, None
            for fence, child in node.items:
                low, high, keys, level = walk(child, depth + 1)
                if low != fence or (last is not None and last >= low):
                    raise Corrupt(f"page {index}: bad fence or overlapping ranges")
                if leaf_depth is not None and level != leaf_depth:
                    raise Corrupt(f"page {index}: unequal leaf depths")
                first = low if first is None else first
                last, total, leaf_depth = high, total + keys, level
            return first, last, total, leaf_depth

        _, _, observed, height = walk(root, 1) if root else (None, None, 0, 0)
        if observed != count:
            raise Corrupt("root count differs from tree")
        return len(visited), height

    def _recover(self):
        self.slots = []
        roots = []
        for slot in range(2):
            try:
                gen, root, count = read_root(self.fd, slot)
                if root >= os.fstat(self.fd).st_size // PAGE and root:
                    raise Corrupt("root beyond end of complete pages")
                pages, height = self._inspect(root, count)
                roots.append((gen, root, count))
                self.slots.append(dict(slot=slot, valid=True, generation=gen, root=root,
                                       keys=count, reachable_pages=pages, height=height))
            except Corrupt as exc:
                self.slots.append(dict(slot=slot, valid=False, reason=str(exc)))
        if not roots:
            raise Corrupt(f"no complete generation: {self.slots}")
        self.generation, self.root, self.count = max(roots)

    def check(self):
        self._recover()
        size = os.fstat(self.fd).st_size
        return dict(generation=self.generation, keys=self.count, slots=self.slots,
                    file_pages=size // PAGE, trailing_bytes=size % PAGE)

    def get(self, key):
        encoded = utf8(key, KEY_LIMIT, "key")
        ref = self.root
        while ref:
            node = self._node(ref)
            keys = [k for k, _ in node.items]
            i = bisect_right(keys, encoded) - 1
            if i < 0:
                break
            k, ref = node.items[i]
            if node.leaf:
                return ref.decode() if k == encoded else None
        return None

    def scan(self, start=None, stop=None):
        """Yield UTF-8 ordered rows in the half-open interval [start, stop)."""
        yield from self._scan_root(self.root, start, stop)

    def _scan_root(self, root, start=None, stop=None):
        low = None if start is None else utf8(start, KEY_LIMIT, "bound")
        high = None if stop is None else utf8(stop, KEY_LIMIT, "bound")

        def visit(ref):
            node = self._node(ref)
            keys = [k for k, _ in node.items]
            if node.leaf:
                begin = 0 if low is None else bisect_left(keys, low)
                end = len(keys) if high is None else bisect_left(keys, high)
                for k, v in node.items[begin:end]:
                    yield k.decode(), v.decode()
                return
            begin = 0 if low is None else max(0, bisect_right(keys, low) - 1)
            end = len(keys) if high is None else bisect_left(keys, high)
            for _, child in node.items[begin:end]:
                yield from visit(child)

        if root and (low is None or high is None or low < high):
            yield from visit(root)

    def _edit(self, ref, key, value):
        """Return replacement (minimum, reference) entries plus the key-count delta."""
        node = self._node(ref)
        items = list(node.items)
        keys = [k for k, _ in items]
        if node.leaf:
            i = bisect_left(keys, key)
            found = i < len(keys) and keys[i] == key
            if value is None and not found or found and items[i][1] == value:
                return [(keys[0], ref)], 0
            if value is None:
                del items[i]
            else:
                items[i:i + int(found)] = [(key, value)]
            delta = -1 if value is None else int(not found)
        else:
            i = max(0, bisect_right(keys, key) - 1)
            replacement, delta = self._edit(items[i][1], key, value)
            if replacement == [items[i]]:
                return [(keys[0], ref)], 0
            items[i:i + 1] = replacement
        if not items:
            return [], delta
        mid = len(items) // 2
        parts = [items] if len(items) <= FANOUT else [items[:mid], items[mid:]]
        return [(p[0][0], Node(node.leaf, tuple(p))) for p in parts], delta

    def batch(self, operations, hook=lambda event: None):
        """Validate/execute sequential operations in memory, then publish one root."""
        if self.fd is None or not self.writable:
            raise ValueError("batch requires an open writer")
        if not isinstance(operations, list):
            raise ValueError("expected a JSON array of operations")
        root, count = self.root, self.count
        for op in operations:
            if not isinstance(op, (list, tuple)) or not op:
                raise ValueError("expected [put,key,value] or [del,key]")
            if op[0] == "put" and len(op) == 3:
                value = utf8(op[2], VALUE_LIMIT, "value")
            elif op[0] == "del" and len(op) == 2:
                value = None
            else:
                raise ValueError("expected [put,key,value] or [del,key]")
            key = utf8(op[1], KEY_LIMIT, "key")
            if not root:
                if value is not None:
                    root, count = Node(True, ((key, value),)), 1
                continue
            replacements, delta = self._edit(root, key, value)
            count += delta
            if len(replacements) == 2:
                root = Node(False, tuple(replacements))
            else:
                root = replacements[0][1] if replacements else 0
        # A surviving subtree may have been flushed in an earlier transaction.
        # Canonicalize the final root without copying its unmodified pages.
        while root:
            node = self._node(root)
            if node.leaf or len(node.items) != 1:
                break
            root = node.items[0][1]
        next_page = max(2, (os.fstat(self.fd).st_size + PAGE - 1) // PAGE)

        def flush(ref):
            nonlocal next_page
            if isinstance(ref, int):
                return ref
            entries = ref.items if ref.leaf else [(k, flush(v)) for k, v in ref.items]
            address = next_page
            next_page += 1
            image = encode_node(address, ref.leaf, entries)
            write_at(self.fd, image, address * PAGE)
            hook("page-written")
            return address

        generation = self.generation + 1
        try:
            hook("before-pages")
            root = flush(root)
            os.fsync(self.fd)
            hook("data-synced")
            offset = generation % 2 * PAGE
            image = root_image(generation, root, count)
            write_at(self.fd, image[:PAGE // 2], offset)
            hook("half-root")
            write_at(self.fd, image[PAGE // 2:], offset + PAGE // 2)
            hook("root-written")
            os.fsync(self.fd)
            hook("root-synced")
        except BaseException:
            # A failed write or sync has an indeterminate result. Reopen to select a root.
            self.close()
            raise
        self.generation, self.root, self.count = generation, root, count
        return dict(generation=generation, root=root, keys=count)
