"""Row-set model of one parent/child connection. Does not import SQLite."""
from dataclasses import dataclass, field


@dataclass
class Rows:
    parents: set = field(default_factory=set)
    children: dict = field(default_factory=dict)

    def copy(self):
        return Rows(self.parents.copy(), self.children.copy())

    def debts(self):
        return [(kid, parent) for kid, parent in sorted(self.children.items())
                if parent is not None and parent not in self.parents]


@dataclass
class Frame:
    name: str
    rows: Rows


class Rejected(Exception):
    def __init__(self, code, boundary):
        self.code = code
        self.boundary = boundary


class Ledger:
    def __init__(self, schema):
        self.schema = schema
        self.rows = Rows()
        self.start = None
        self.origin = None
        self.frames = []

    def finish(self):
        self.start = None
        self.origin = None
        self.frames.clear()

    def settle(self, boundary):
        if self.rows.debts():
            raise Rejected("foreign_key", boundary)

    def match(self, name):
        for index in range(len(self.frames) - 1, -1, -1):
            if self.frames[index].name.lower() == name.lower():
                return index
        raise Rejected("unknown_savepoint", "transaction_control")

    def control(self, op):
        verb = op["op"]
        if verb == "begin":
            if self.start is not None:
                raise Rejected("already_in_transaction", "transaction_control")
            self.start, self.origin = self.rows.copy(), "begin"
        elif verb == "savepoint":
            if self.start is None:
                self.start, self.origin = self.rows.copy(), "savepoint"
            self.frames.append(Frame(op["name"], self.rows.copy()))
        elif verb in ("commit", "rollback"):
            if self.start is None:
                raise Rejected("no_transaction", "transaction_control")
            if verb == "commit":
                self.settle("commit")
            else:
                self.rows = self.start
            self.finish()
        else:
            index = self.match(op["name"])
            if verb == "rollback_to":
                self.rows = self.frames[index].rows.copy()
                del self.frames[index + 1:]
            elif index == 0 and self.origin == "savepoint":
                self.settle("outer_release")
                self.finish()
            else:
                del self.frames[index:]

    def modify(self, op):
        verb, key = op["op"], op["id"]
        proposed = self.rows.copy()
        if verb == "insert_parent":
            if key in proposed.parents:
                raise Rejected("primary_key", "row")
            proposed.parents.add(key)
        elif verb in ("update_parent", "delete_parent"):
            if key not in proposed.parents or op.get("new_id") == key:
                return
            if verb == "update_parent" and op["new_id"] in proposed.parents:
                raise Rejected("primary_key", "row")
            action = self.schema.on_delete if verb == "delete_parent" else self.schema.on_update
            if action == "RESTRICT" and key in proposed.children.values():
                raise Rejected("foreign_key", "parent_action")
            proposed.parents.remove(key)
            if verb == "update_parent":
                proposed.parents.add(op["new_id"])
        elif verb == "insert_child":
            if key in proposed.children:
                raise Rejected("primary_key", "row")
            proposed.children[key] = op["parent"]
        elif verb == "update_child" and key in proposed.children:
            proposed.children[key] = op["parent"]
        elif verb == "delete_child":
            proposed.children.pop(key, None)
        if (self.schema.timing == "immediate" or self.start is None) and proposed.debts():
            boundary = "statement_end" if self.schema.timing == "immediate" else "autocommit_end"
            raise Rejected("foreign_key", boundary)
        self.rows = proposed

    def step(self, op, number):
        error = None
        try:
            if "id" in op:
                self.modify(op)
            else:
                self.control(op)
        except Rejected as e:
            error = {"code": e.code, "boundary": e.boundary}
        return {
            "step": number, "operation": dict(op), "ok": error is None, "error": error,
            "in_transaction": self.start is not None, "transaction_origin": self.origin,
            "can_continue_in_transaction": self.start is not None,
            "savepoints": [frame.name for frame in self.frames],
            "parents": sorted(self.rows.parents),
            "children": [list(row) for row in sorted(self.rows.children.items())],
            "violations": [{"child_id": kid, "missing_parent": parent} for kid, parent in self.rows.debts()],
        }


def replay(schema, operations):
    model = Ledger(schema)
    steps = [model.step(op, i) for i, op in enumerate(operations, 1)]
    first = next(({"step": s["step"], "operation": dict(s["operation"]), **s["error"]}
                  for s in steps if not s["ok"]), None)
    return {"first_failure": first, "steps": steps}
