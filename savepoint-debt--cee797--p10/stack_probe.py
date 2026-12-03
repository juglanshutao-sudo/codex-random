"""Identify active savepoints through destructive SQL on disposable prefix replays."""
from sqlite_oracle import Oracle, quote


def inspect_prefix(schema, operations, observations):
    # Only SAVEPOINT can introduce a name. The case switched spelling exercises SQLite lookup.
    names = sorted({op["name"].lower() for op in operations if op["op"] == "savepoint"})
    marker_name = "_ledger_probe"
    while marker_name in (schema.pt.lower(), schema.ct.lower()):
        marker_name += "_"
    marker_table = "temp." + quote(marker_name)
    observations_by_name = []
    matched = {}
    failures = []
    for name in names:
        db = Oracle(schema)
        attempts = []
        observations_by_name.append({"lookup": name.swapcase(), "attempts": attempts})
        try:
            db.db.execute(f"CREATE TEMP TABLE {quote(marker_name)} (stamp INTEGER)")
            db.db.execute(f"INSERT INTO {marker_table} VALUES (NULL)")
            for n, (op, original) in enumerate(zip(operations, observations, strict=True), 1):
                if op["op"] == "savepoint":
                    # The next ROLLBACK TO this frame will restore this unique creation step.
                    db.db.execute(f"UPDATE {marker_table} SET stamp = ?", (n,))
                repeated = db.step(op, n)
                if repeated != original:
                    failures.append({"reason": "instrumented prefix differs", "step": n,
                                     "original": original, "instrumented": repeated})
                    break
            else:
                # Each successful RELEASE removes at least one frame, even for repeated names.
                for occurrence in range(len(operations) + 1):
                    lookup = name.swapcase()
                    branch_step = len(operations) + 2 * occurrence + 1
                    back = db.step({"op": "rollback_to", "name": lookup}, branch_step)
                    witness = {"rollback_to": back}
                    attempts.append(witness)
                    if not back["ok"]:
                        if not back["error"]["message"].startswith("no such savepoint:"):
                            failures.append({"reason": "unexpected ROLLBACK TO failure", "observation": back})
                        break
                    stamp = db.db.execute(f"SELECT stamp FROM {marker_table}").fetchone()[0]
                    witness["restored_creation_step"] = stamp
                    if (type(stamp) is not int or not 1 <= stamp <= len(operations)
                            or operations[stamp-1].get("op") != "savepoint"
                            or operations[stamp-1]["name"].lower() != name or stamp in matched):
                        failures.append({"reason": "invalid or repeated creation step", "stamp": stamp})
                        break
                    matched[stamp] = operations[stamp-1]["name"]
                    released = db.step({"op": "release", "name": lookup}, branch_step + 1)
                    witness["release"] = released
                    if not released["ok"]:
                        failures.append({"reason": "could not peel identified frame", "observation": released})
                        break
                else:
                    failures.append({"reason": "more frames than creation statements"})
        finally:
            db.db.close()
    return {"after_step": len(operations), "replay_branches": len(names), "frames": [
                {"created_at": n, "name": matched[n]} for n in sorted(matched)],
            "name_probes": observations_by_name, "probe_errors": failures}
