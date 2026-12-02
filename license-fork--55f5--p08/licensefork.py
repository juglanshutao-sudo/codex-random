"""LicenseFork: evaluate SPDX 2.x package expressions against explicit local rules."""
import argparse
import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

DATA = json.loads(Path(__file__).with_name("spdx-ids.json").read_text(encoding="utf-8"))
LICENSES = {name.lower(): name for name in DATA["licenses"]}
EXCEPTIONS = {name.lower(): name for name in DATA["exceptions"]}
STATUSES = ("deny", "review", "allow")
SPECIAL = {"NOASSERTION", "NONE"}
OPERATORS = {"AND", "OR", "WITH"}
LEX = re.compile(r"[ \t\r\n]+|[A-Za-z0-9.:+-]+|[()]|.", re.DOTALL)
REF = re.compile(r"(?:DocumentRef-[a-zA-Z0-9.-]+:)?LicenseRef-[a-zA-Z0-9.-]+")
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9.-]*")


class Problem(ValueError):
    def __init__(self, message, start, end):
        self.message = message
        self.span = [start, end]
        super().__init__(f"{message} at [{start},{end})")


def leaf(name, start, end, known, special=False):
    return {"kind": "atom", "span": [start, end], "atom": name,
            "known": known, "special": special}


class Parser:
    def __init__(self, source):
        if len(source) > 65536:
            raise Problem("expression exceeds 65536 characters", 65536, len(source))
        self.tokens = [(m[0], m.start(), m.end()) for m in LEX.finditer(source)
                       if m[0][0] not in " \t\r\n"]
        if len(self.tokens) > 8192:
            raise Problem("expression exceeds 8192 tokens", self.tokens[8192][1], len(source))
        self.tokens.append(("", len(source), len(source)))
        self.i = 0

    @property
    def current(self):
        return self.tokens[self.i]

    def take(self):
        token = self.current
        self.i += 1
        return token

    def fail(self, reason):
        raise Problem(reason, *self.current[1:])

    def parse(self):
        if self.current[0] in SPECIAL and len(self.tokens) == 2:
            name, start, end = self.take()
            return leaf(name, start, end, False, special=True)
        node = self.disjunction(0)
        if self.current[0]:
            self.fail("unexpected token after expression")
        return node

    def chain(self, op, read, depth):
        first = read(depth)
        if self.current[0] != op:
            return first
        children = [first]
        while self.current[0] == op:
            self.take()
            children.append(read(depth))
        return {"kind": op, "span": [first["span"][0], children[-1]["span"][1]],
                "children": children}

    def disjunction(self, depth):
        return self.chain("OR", self.conjunction, depth)

    def conjunction(self, depth):
        return self.chain("AND", self.primary, depth)

    def primary(self, depth):
        if self.current[0] == "(":
            if depth >= 48:
                self.fail("group nesting exceeds 48")
            _, start, _ = self.take()
            child = self.disjunction(depth + 1)
            if self.current[0] != ")":
                self.fail("expected closing parenthesis")
            _, _, end = self.take()
            return {"kind": "group", "span": [start, end], "children": [child]}
        name, start, end = self.current
        if name in OPERATORS or name in SPECIAL:
            self.fail("expected license identifier")
        if REF.fullmatch(name):
            atom, known = name, True
        else:
            base = name.removesuffix("+")
            if not ID.fullmatch(base) or base.startswith(("DocumentRef-", "LicenseRef-")):
                self.fail("expected simple license identifier or license reference")
            atom = LICENSES.get(base.lower(), base) + ("+" if name.endswith("+") else "")
            known = base.lower() in LICENSES
        self.take()
        if self.current[0] == "WITH":
            self.take()
            exception, _, end = self.current
            if not ID.fullmatch(exception) or exception in SPECIAL | OPERATORS:
                self.fail("expected exception identifier after WITH")
            canonical = EXCEPTIONS.get(exception.lower())
            known = known and canonical is not None
            atom += " WITH " + (canonical or exception)
            self.take()
        return leaf(atom, start, end, known)


def make_policy(data):
    if not isinstance(data, dict) or set(data) - set(STATUSES):
        raise ValueError("policy must be an object containing only allow, review, deny arrays")
    rules = {}
    for status in STATUSES:
        entries = data.get(status, [])
        if not isinstance(entries, list) or any(not isinstance(x, str) for x in entries):
            raise ValueError(f"{status} must be an array of expression strings")
        for index, entry in enumerate(entries):
            path = f"/{status}/{index}"
            try:
                node = Parser(entry).parse()
            except Problem as exc:
                raise ValueError(f"invalid policy {path}: {exc}") from exc
            if node["kind"] != "atom" or not node["known"]:
                raise ValueError(f"{path} needs one known license, exact WITH pair, or LicenseRef")
            atom = node["atom"]
            if atom in rules:
                raise ValueError(f"repeated policy atom {atom} in {path} and {rules[atom][1]}")
            rules[atom] = (status, path)
    return rules


def evaluate(node, rules):
    kind = node["kind"]
    if kind == "atom":
        atom = node["atom"]
        if atom in rules:
            node["status"], node["rule"] = rules[atom]
            node["reason"] = "explicit policy"
        else:
            node["status"] = "review"
            if node["special"]:
                node["reason"] = "SPDX package field states " + atom
            elif not node["known"]:
                node["reason"] = "unrecognized identifier in pinned SPDX list"
            else:
                node["reason"] = "no exact policy rule"
        return node["status"]
    statuses = [evaluate(child, rules) for child in node["children"]]
    if kind == "OR":
        node["status"] = max(statuses, key=STATUSES.index)
        node["selectable"] = [i for i, s in enumerate(statuses) if s == "allow"]
        if node["selectable"]:
            node["choice"] = node["selectable"][0]
    else:
        node["status"] = min(statuses, key=STATUSES.index)
    return node["status"]


def witnesses(node):
    if node["kind"] == "atom":
        return [{"atom": node["atom"], "span": node["span"], "rule": node["rule"]}]
    children = node["children"]
    if node["kind"] == "OR":
        children = [children[node["choice"]]]
    return [atom for child in children for atom in witnesses(child)]


def assess(source, rules):
    row = {"expression": source}
    try:
        root = Parser(source).parse()
    except Problem as exc:
        return {**row, "status": "error", "reason": exc.message, "span": exc.span}
    status = evaluate(root, rules)
    return {**row, "status": status, "proof": root,
            "witness": witnesses(root) if status == "allow" else []}


def unique_object(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON key {k!r}")
        obj[k] = v
    return obj


def read_json(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rb") as stream:
        return json.load(stream, object_pairs_hook=unique_object)


def batch(doc, field, rules):
    if (not isinstance(doc, dict) or doc.get("spdxVersion") not in
            ("SPDX-2.2", "SPDX-2.3") or not isinstance(doc.get("packages"), list)):
        raise ValueError("expected an SPDX-2.2 or SPDX-2.3 document with a packages array")
    rows = []
    for i, pkg in enumerate(doc["packages"]):
        row = {"pointer": f"/packages/{i}/{field}", "field": field}
        if not isinstance(pkg, dict):
            row.update(status="error", reason="invalid package record")
        else:
            row.update(package=pkg.get("name"), spdx_id=pkg.get("SPDXID"))
            if field not in pkg:
                row.update(status="review", reason="package field absent")
            elif not isinstance(pkg[field], str):
                row.update(status="error", reason="expected a string field")
            else:
                row.update(assess(pkg[field], rules))
        rows.append(row)
    return rows


def explain(node, indent="    "):
    lo, hi = node["span"]
    detail = node.get("atom", node["kind"])
    if "reason" in node:
        detail += " — " + node["reason"] + (" " + node["rule"] if "rule" in node else "")
    if node["kind"] == "OR":
        detail += f" — allowed child indices {node['selectable']}"
        if "choice" in node:
            detail += f", selected {node['choice']}"
    print(f"{indent}[{lo},{hi}) {node['status']:6} {detail}")
    for child in node.get("children", []):
        explain(child, indent + "  ")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["expr", "sbom"])
    p.add_argument("source", help="quoted expression or path to an SPDX JSON file (also .gz)")
    p.add_argument("--policy", required=True, help="JSON with arrays of exact atoms")
    p.add_argument("--field", choices=["licenseConcluded", "licenseDeclared"],
                   default="licenseConcluded", help="chosen SBOM field (default: licenseConcluded)")
    p.add_argument("--json", action="store_true", help="report all evidence in JSON")
    p.add_argument("--explain", action="store_true", help="print every proof node")
    args = p.parse_args(argv)
    try:
        rules = make_policy(read_json(args.policy))
        if args.mode == "expr":
            rows = [assess(args.source, rules)]
        else:
            rows = batch(read_json(args.source), args.field, rules)
    except (ValueError, OSError, EOFError, RecursionError) as exc:
        print(f"licensefork: {exc}", file=sys.stderr)
        return 2
    counts = Counter(r["status"] for r in rows)
    if args.json:
        print(json.dumps({"spdxList": DATA["sourceVersion"], "rows": rows,
                          "counts": counts}, indent=2, ensure_ascii=False))
    else:
        for row in rows:
            package = " ".join(str(row[k]) for k in ("package", "spdx_id", "pointer") if k in row)
            print(f"{row['status'].upper():6} {package} {row.get('expression', '')}".rstrip())
            if row.get("witness"):
                print("  selected " + " AND ".join(a["atom"] for a in row["witness"]))
            if "reason" in row:
                print(" ", row["reason"], row.get("span", ""))
            if "proof" in row and (args.explain or row["status"] != "allow"):
                explain(row["proof"])
        print("counts", " ".join(f"{key}={counts[key]}" for key in (*STATUSES, "error")))
    if counts["error"]:
        return 2
    return int(bool(counts["deny"] or counts["review"]))


if __name__ == "__main__":
    sys.exit(main())
