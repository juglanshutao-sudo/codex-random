"""Query expanded identities at a source position in each execution."""
from collections import Counter
import re


def position(value):
    if not re.fullmatch(r"[1-9][0-9]{0,6}:[1-9][0-9]{0,6}", value):
        raise ValueError("expected positive LINE:COLUMN")
    return tuple(map(int, value.split(":")))


def hit(record, point):
    line, start = position(record["at"])
    return line == point[0] and start <= point[1] < start + len(record["name"])


def inspect_mode(result, point):
    calls = {c["id"]: c for c in result["calls"]}
    rows = []

    def chain(ids):
        return [dict(id=i, name=calls[i]["name"], at=calls[i]["at"],
                     definition_at=result["definitions"][calls[i]["macro"]]["at"]) for i in ids]

    transfers = result["transfers"]

    def route_steps(route):
        return [{k: transfers[key][k] for k in ("id", "call", "parameter", "formal_at", "use_at", "actual_at")}
                for key in route]

    def record(kind, item, target, identity, frames=None, route=None):
        rows.append(dict(kind=kind, name=item["name"], at=item["at"],
                         calls=chain(item["calls"] if frames is None else frames), via=item["via"],
                         target=dict(id=identity, **target), target_calls=chain(target.get("calls", ())),
                         route_steps=route_steps(item["route"] if route is None else route),
                         target_route=route_steps(target.get("route", ()))))
        return rows[-1]

    for ref in result["references"]:
        if hit(ref, point):
            key = ref["binding"]
            record("read", ref, result["bindings"][key], key)
    for key, binder in result["bindings"].items():
        if hit(binder, point):
            record("bind", binder, binder, key)

    uses = {}
    for call in result["calls"]:
        key = call["macro"]
        uses.setdefault(key, []).append(dict(id=call["id"], at=call["at"]))
        if hit(call, point):
            parents = []
            frame = call
            while frame:
                parents.append(frame["id"])
                frame = calls.get(frame["parent"])
            record("macro-call", call, result["definitions"][key], key, frames=parents[::-1])

    selected = {}
    observed_formals = set()
    for key, hop in transfers.items():
        definition_key = calls[hop["call"]]["macro"]
        observed_formals.add((definition_key, hop["parameter"]))
        for kind, site in (("substitute", "use_at"), ("formal", "formal_at")):
            item = dict(name=hop["parameter"], at=hop[site], calls=hop["calls"], via=hop["via"], route=hop["route"])
            if hit(item, point):
                target = dict(at=hop["actual_at"], origin=hop["actual_origin"])
                row = record(kind, item, target, key, route=hop["route"] + [key])
                row["reads"] = []
                selected.setdefault(key, []).append(row["reads"])

    if selected:
        for ref in result["references"]:
            for key in ref["route"]:
                for reads in selected.get(key, ()):
                    reads.append(dict(name=ref["name"], at=ref["at"], binding=ref["binding"],
                                      binding_at=result["bindings"][ref["binding"]]["at"]))

    for key, definition in result["definitions"].items():
        if hit(definition, point):
            record("macro-definition", definition, definition, key)["uses"] = uses.get(key, [])
        for name, at in definition["parameter_sites"].items():
            item = dict(definition, name=name, at=at)
            if (key, name) not in observed_formals and hit(item, point):
                record("unused-formal", item, item, key + "." + name)["reads"] = []
    error = result.get("error")
    if error and hit(dict(error, name=error.get("name", "?")), point):
        rows.append(dict(kind="error", at=error["at"], code=error["code"], message=error["message"],
                         calls=chain(error.get("calls", ())), via=error.get("via", []),
                         route_steps=route_steps(error.get("route", ()))))
    return dict(mode=result["mode"], rows=rows, **({"error": error} if error else {"value": result["value"]}))



def signatures(rows):
    """Compare the observed lookup by source call path, independent of mode-local ID numbering."""
    def path(frames):
        return tuple((f["at"], f["definition_at"]) for f in frames)
    def route(hops):
        return tuple((h["formal_at"], h["use_at"], h["actual_at"]) for h in hops)
    return Counter((row["kind"], row["at"], path(row["calls"]), row.get("code"),
                    row.get("target", {}).get("at"), path(row.get("target_calls", ())),
                    route(row["route_steps"]), route(row.get("target_route", ())),
                    tuple(item["at"] for item in row.get("uses", ())),
                    tuple((r["at"], r["binding_at"]) for r in row.get("reads", ()))) for row in rows)



def explain(results, point):
    modes = [inspect_mode(result, point) for result in results]
    status = "no-match"
    if any(m["rows"] for m in modes):
        status = "matched"
        if len(modes) == 2:
            status = "same" if signatures(modes[0]["rows"]) == signatures(modes[1]["rows"]) else "different"
    return dict(position=f"{point[0]}:{point[1]}", status=status, modes=modes)


def print_query(query):
    print(f"{query['position']} | {query['status']}")
    for mode in query["modes"]:
        outcome = f"value {mode['value']}" if "value" in mode else f"{mode['error']['code']} at {mode['error']['at']}"
        print(f"{mode['mode']} | {outcome}")
        if not mode["rows"]:
            print("  no visited identifier or diagnostic at this position")
        for row in mode["rows"]:
            if row["kind"] == "error":
                print(f"  {row['code']} at {row['at']} | {row['message']}")
            else:
                target = row["target"]
                print(f"  {row['kind']} {row['name']} at {row['at']} -> {target['id']} at {target['at']} [{target['origin']}]")
            if row["calls"]:
                steps = [f"{frame['id']} {frame['name']}@{frame['at']} (defined {frame['definition_at']})"
                         for frame in row["calls"]]
                print("    calls  " + " > ".join(steps))
            if row["via"]:
                print("    arguments  " + " > ".join(row["via"]))
            for hop in row["route_steps"]:
                print(f"    {hop['call']}.{hop['parameter']}  formal {hop['formal_at']},"
                      f" used {hop['use_at']} -> argument {hop['actual_at']}")
            if "reads" in row:
                reads = [f"{r['name']}@{r['at']} -> {r['binding']}@{r['binding_at']}" for r in row["reads"]]
                print("    resulting reads  " + (", ".join(reads) or "none"))
            if "uses" in row:
                uses = [f"{u['id']}@{u['at']}" for u in row["uses"]]
                print("    called from  " + (", ".join(uses) or "no calls"))
