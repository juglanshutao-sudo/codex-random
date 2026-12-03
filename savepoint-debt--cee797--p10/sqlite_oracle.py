"""Independent translation to parameterized SQL and direct observations."""
import sqlite3


def quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'


class Oracle:
    def __init__(self, schema):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.schema = schema
        pt, pk, ct, ck, fk = map(quote, (schema.pt, schema.pk, schema.ct, schema.ck, schema.fk))
        self.db.execute("PRAGMA foreign_keys = ON")
        if self.db.execute("PRAGMA foreign_keys").fetchone() != (1,):
            raise RuntimeError("SQLite foreign key enforcement is unavailable")
        self.db.execute(f"CREATE TABLE {pt} ({pk} INTEGER PRIMARY KEY)")
        self.db.execute(f"""CREATE TABLE {ct} (
            {ck} INTEGER PRIMARY KEY, {fk} INTEGER REFERENCES {pt}({pk})
            ON DELETE {schema.on_delete} ON UPDATE {schema.on_update}
            DEFERRABLE INITIALLY {schema.timing})""")
        self.parents_sql = f"SELECT {pk} FROM {pt} ORDER BY {pk}"
        self.children_sql = f"SELECT {ck}, {fk} FROM {ct} ORDER BY {ck}"
        self.writes = {
            "insert_parent": (f"INSERT INTO {pt} ({pk}) VALUES (?)", ("id",)),
            "update_parent": (f"UPDATE {pt} SET {pk}=? WHERE {pk}=?", ("new_id", "id")),
            "delete_parent": (f"DELETE FROM {pt} WHERE {pk}=?", ("id",)),
            "insert_child": (f"INSERT INTO {ct} ({ck},{fk}) VALUES (?,?)", ("id", "parent")),
            "update_child": (f"UPDATE {ct} SET {fk}=? WHERE {ck}=?", ("parent", "id")),
            "delete_child": (f"DELETE FROM {ct} WHERE {ck}=?", ("id",)),
        }

    def sql(self, op):
        verb = op["op"]
        if verb in self.writes:
            sql, args = self.writes[verb]
            return sql, [op[k] for k in args]
        if verb in ("savepoint", "release", "rollback_to"):
            cmd = {"savepoint": "SAVEPOINT", "release": "RELEASE", "rollback_to": "ROLLBACK TO"}[verb]
            return cmd + " " + quote(op["name"]), []
        return verb.upper(), []

    def step(self, op, number):
        sql, args = self.sql(op)
        error = None
        try:
            self.db.execute(sql, args)
        except sqlite3.DatabaseError as exc:
            error = {"sqlite_name": exc.sqlite_errorname, "message": str(exc)}
        return {
            "step": number, "sql": sql, "parameters": args, "ok": error is None, "error": error,
            "in_transaction": self.db.in_transaction,
            "parents": [r[0] for r in self.db.execute(self.parents_sql)],
            "children": [list(r) for r in self.db.execute(self.children_sql)],
            "foreign_key_check": sorted([list(r) for r in self.db.execute("PRAGMA foreign_key_check")]),
        }


def expected_error(raw, op, schema):
    if raw["ok"]:
        return None
    error = raw["error"]
    name = error["sqlite_name"]
    if name == "SQLITE_CONSTRAINT_PRIMARYKEY":
        return {"code": "primary_key", "boundary": "row"}
    if name == "SQLITE_CONSTRAINT_TRIGGER" and error["message"] == "FOREIGN KEY constraint failed":
        return {"code": "foreign_key", "boundary": "parent_action"}
    if name == "SQLITE_CONSTRAINT_FOREIGNKEY":
        boundary = {"release": "outer_release", "commit": "commit"}.get(op["op"])
        if boundary is None:
            boundary = "statement_end" if schema.timing == "immediate" else "autocommit_end"
        return {"code": "foreign_key", "boundary": boundary}
    if name == "SQLITE_ERROR":
        message = error["message"]
        if message.startswith("no such savepoint:"):
            code = "unknown_savepoint"
        elif message.endswith("no transaction is active"):
            code = "no_transaction"
        elif message == "cannot start a transaction within a transaction":
            code = "already_in_transaction"
        else:
            return error
        return {"code": code, "boundary": "transaction_control"}
    return error


def compare(schema, operations, model_steps):
    db = Oracle(schema)
    records, differences = [], []
    try:
        for number, (op, model) in enumerate(zip(operations, model_steps, strict=True), 1):
            raw = db.step(op, number)
            records.append(raw)
            for key in ("ok", "in_transaction", "parents", "children"):
                if model[key] != raw[key]:
                    differences.append({"step": number, "field": key, "model": model[key], "sqlite": raw[key]})
            # Keep all four PRAGMA columns. Attach the missing parent key from SQLite's child rows.
            child_keys = dict(raw["children"])
            actual = [[*r, child_keys[r[1]]] for r in raw["foreign_key_check"]]
            predicted = [[schema.ct, d["child_id"], schema.pt, 0, d["missing_parent"]]
                         for d in model["violations"]]
            if actual != predicted:
                differences.append({"step": number, "field": "violations", "model": predicted, "sqlite": actual})
            expected = expected_error(raw, op, schema)
            if expected != model["error"]:
                differences.append({"step": number, "field": "error", "model": model["error"], "sqlite": expected})
    finally:
        db.db.close()
    return {"sqlite_version": sqlite3.sqlite_version, "steps_compared": len(records),
            "differences": differences, "sqlite_steps": records}
