"""Independent reference semantics: objects have permanent string keys.

Reachability uses mark-and-sweep on a dictionary. There are no physical addresses,
forwarding cells, semispaces, or scan/free cursors in this interpreter.
"""
import re


class BadInstruction(ValueError):
    pass


def identifier(s):
    if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', s) is None:
        raise BadInstruction("root name")
    return s


class Model:
    def __init__(self, capacity):
        self.capacity = capacity
        self.table = {}
        self.names = {}
        self.next_id = 1

    def get(self, s):
        if re.fullmatch(r'-?[0-9]+', s):
            return int(s)
        path = s.split('.')
        if not path[0].startswith('$'):
            raise BadInstruction("root operand")
        try:
            v = self.names[identifier(path[0][1:])]
            for part in path[1:]:
                v = self.table[v][self.offset(part)]
        except (KeyError, IndexError) as exc:
            raise BadInstruction("missing root, object or field") from exc
        return v

    @staticmethod
    def offset(s):
        if re.fullmatch(r'[0-9]+', s) is None:
            raise BadInstruction("field index")
        return int(s)

    def occupied(self):
        return sum(1 + len(fields) for fields in self.table.values())

    def sweep(self, pending=()):
        todo = list(self.names.values()) + list(pending)
        marked = set()
        while todo:
            obj = todo.pop()
            if isinstance(obj, str) and obj not in marked:
                marked.add(obj)
                todo.extend(self.table[obj])
        self.table = {key: val for key, val in self.table.items() if key in marked}

    def execute(self, tokens):
        op, *a = tokens
        if op == 'alloc' and a:
            dst = identifier(a[0])
            width = len(a)
            if width > self.capacity:
                raise BadInstruction("heap full")
            values = [self.get('$' + arg[1:] if arg.startswith('!') else arg) for arg in a[1:]]
            taken = {identifier(t[1:]) for t in a[1:] if t.startswith('!')}
            saved = {key: self.names.pop(key) for key in taken}
            if self.occupied() + width > self.capacity:
                self.sweep(values)
            if self.occupied() + width > self.capacity:
                self.names.update(saved)
                raise BadInstruction("heap full")
            obj = f'object-{self.next_id}'
            self.next_id += 1
            self.names[dst] = obj
            self.table[obj] = values
            return obj
        elif op == 'bind' and len(a) == 2:
            key, val = identifier(a[0]), self.get(a[1])
            if isinstance(val, int):
                raise BadInstruction("reference required")
            self.names[key] = val
            return val
        elif op == 'drop' and len(a) == 1:
            if identifier(a[0]) not in self.names:
                raise BadInstruction("missing root")
            del self.names[a[0]]
        elif op == 'read' and len(a) == 1:
            return self.get(a[0])
        elif op == 'alias' and len(a) == 2:
            left, right = map(self.get, a)
            if isinstance(left, int) or isinstance(right, int):
                raise BadInstruction("expected two refs")
            return left == right
        elif op == 'write' and len(a) == 3:
            obj, idx, val = self.get(a[0]), self.offset(a[1]), self.get(a[2])
            if obj not in self.table or idx >= len(self.table[obj]):
                raise BadInstruction("missing field")
            self.table[obj][idx] = val
        elif op == 'gc' and not a:
            self.sweep()
        elif op == 'graph' and not a:
            return self.graph()
        else:
            raise BadInstruction("unknown instruction or operand count")

    def graph(self, with_ids=False):
        keys = list(dict.fromkeys(self.names[k] for k in sorted(self.names)))
        ids = {value: i for i, value in enumerate(keys)}
        roots = {k: {"ref": ids[v]} for k, v in sorted(self.names.items())}
        rows = []
        for key in keys:
            row = []
            for v in self.table[key]:
                if isinstance(v, int):
                    row.append({"int": v})
                else:
                    if v not in ids:
                        ids[v] = len(keys)
                        keys.append(v)
                    row.append({"ref": ids[v]})
            rows.append(row)
        graph = dict(roots=roots, objects=rows)
        if with_ids:
            return graph, keys
        return graph
