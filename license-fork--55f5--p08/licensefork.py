"""LicenseFork: evaluate SPDX 2.x package expressions against explicit local rules."""
import argparse
import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from comparison import compare_rows, print_comparison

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


def digest(data):
    return hashlib.sha256(data).hexdigest()


def custom_ref(atom):
    base = atom.split(" WITH ", 1)[0]
    return base if REF.fullmatch(base) else None


def make_policy(data):
    if not isinstance(data, dict) or set(data) - set(STATUSES):
        raise ValueError("policy must be an object containing only allow, review, deny arrays")
    rules = {}
    for status in STATUSES:
        entries = data.get(status, [])
        if not isinstance(entries, list):
            raise ValueError(f"{status} must be an array")
        for index, entry in enumerate(entries):
            path = f"/{status}/{index}"
            namespace, text_hash = "", ""
            if isinstance(entry, dict):
                if set(entry) != {"atom", "documentNamespace", "extractedTextSha256"}:
                    raise ValueError(f"{path} needs atom, documentNamespace and extractedTextSha256")
                namespace, text_hash = entry["documentNamespace"], entry["extractedTextSha256"]
                if not isinstance(namespace, str) or not namespace.strip():
                    raise ValueError(f"{path} needs a nonempty documentNamespace")
                if not isinstance(text_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", text_hash):
                    raise ValueError(f"{path} needs a lowercase SHA-256 digest")
                entry = entry["atom"]
            if not isinstance(entry, str):
                raise ValueError(f"{path} needs an expression string")
            try:
                node = Parser(entry).parse()
            except Problem as exc:
                raise ValueError(f"invalid policy {path}: {exc}") from exc
            if node["kind"] != "atom" or not node["known"]:
                raise ValueError(f"{path} needs one known license, exact WITH pair, or LicenseRef")
            atom = node["atom"]
            if namespace and not (custom_ref(atom) or "").startswith("LicenseRef-"):
                raise ValueError(f"{path}: binding requires a local LicenseRef")
            key = (atom, namespace, text_hash)
            if key in rules:
                raise ValueError(f"repeated policy atom {atom} in {path} and {rules[key][1]}")
            rules[key] = (status, path)
    return rules


def document_context(doc):
    namespace = doc.get("documentNamespace")
    refs = defaultdict(list)
    infos = doc.get("hasExtractedLicensingInfos")
    if isinstance(infos, list):
        for index, info in enumerate(infos):
            if isinstance(info, dict) and isinstance(info.get("licenseId"), str):
                refs[info["licenseId"]].append((index, info.get("extractedText")))
    return namespace if isinstance(namespace, str) else None, refs


def custom_rule(node, rules, context, ref):
    ns, definitions = context if context is not None else (None, {})
    entries = definitions.get(ref, [])
    node["binding"] = {"documentNamespace": ns, "licenseId": ref}
    if ref.startswith("DocumentRef-"):
        return None, "external LicenseRef document unresolved"
    if context is None:
        return None, "LicenseRef requires SBOM context"
    if not ns or not ns.strip():
        return None, "missing documentNamespace for LicenseRef"
    if len(entries) != 1:
        return None, "missing LicenseRef definition" if not entries else "duplicate LicenseRef definitions"
    index, content = entries[0]
    node["binding"]["textPointer"] = f"/hasExtractedLicensingInfos/{index}/extractedText"
    if not isinstance(content, str) or not content.strip():
        return None, "missing extractedText for LicenseRef"
    try:
        text_hash = digest(content.encode("utf-8"))
    except UnicodeEncodeError:
        return None, "extractedText contains an invalid Unicode scalar"
    node["binding"]["extractedTextSha256"] = text_hash
    rule = rules.get((node["atom"], ns, text_hash))
    if rule:
        return rule, "matched documentNamespace and extractedText hash"
    unbound = rules.get((node["atom"], "", ""))
    if unbound and unbound[0] == "review":
        return unbound, "explicit review for LicenseRef"
    return None, "no exact policy binding for documentNamespace and extractedText hash"


def evaluate(node, rules, context=None):
    kind = node["kind"]
    if kind == "atom":
        atom = node["atom"]
        ref = custom_ref(atom)
        if ref:
            rule, reason = custom_rule(node, rules, context, ref)
        else:
            rule = rules.get((atom, "", ""))
            if rule:
                reason = "explicit policy"
            elif node["special"]:
                reason = "SPDX package field states " + atom
            elif not node["known"]:
                reason = "unrecognized identifier in pinned SPDX list"
            else:
                reason = "no exact policy rule"
        node["reason"] = reason
        node["status"] = "review"
        if rule:
            node["status"], node["rule"] = rule
        return node["status"]
    statuses = [evaluate(child, rules, context) for child in node["children"]]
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


def assess(source, rules, context=None):
    row = {"expression": source}
    try:
        root = Parser(source).parse()
    except Problem as exc:
        return {**row, "status": "error", "reason": exc.message, "span": exc.span}
    status = evaluate(root, rules, context)
    return {**row, "status": status, "proof": root,
            "witness": witnesses(root) if status == "allow" else []}


def unique_object(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON key {k!r}")
        obj[k] = v
    return obj


def read_input(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rb") as stream:
        data = stream.read()
    return json.loads(data, object_pairs_hook=unique_object), digest(data)


def read_json(path):
    return read_input(path)[0]


def load_policy(path):
    data, source_hash = read_input(path)
    rules = make_policy(data)
    normalized = [[*key, value[0]] for key, value in sorted(rules.items())]
    normalized_bytes = json.dumps(normalized, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return rules, {"inputSha256": source_hash, "effectiveSha256": digest(normalized_bytes)}


def batch(doc, field, rules):
    if (not isinstance(doc, dict) or doc.get("spdxVersion") not in
            ("SPDX-2.2", "SPDX-2.3") or not isinstance(doc.get("packages"), list)):
        raise ValueError("expected an SPDX-2.2 or SPDX-2.3 document with a packages array")
    context = document_context(doc)
    ids = Counter()
    if isinstance(doc.get("SPDXID"), str):
        ids[doc["SPDXID"]] += 1
    for collection in ("packages", "files", "snippets"):
        records = doc.get(collection)
        if isinstance(records, list):
            ids.update(record["SPDXID"] for record in records
                       if isinstance(record, dict) and isinstance(record.get("SPDXID"), str))
    rows = []
    for i, pkg in enumerate(doc["packages"]):
        row = {"pointer": f"/packages/{i}/{field}", "field": field}
        if not isinstance(pkg, dict):
            row.update(status="error", reason="invalid package record")
        else:
            name, spdx_id = pkg.get("name"), pkg.get("SPDXID")
            row.update(package=name, spdx_id=spdx_id)
            issues = []
            if not isinstance(name, str) or not name.strip():
                issues.append("missing or invalid name")
            if not isinstance(spdx_id, str) or not re.fullmatch(r"SPDXRef-[A-Za-z0-9.-]+", spdx_id):
                issues.append("missing or invalid SPDXID")
            elif ids[spdx_id] > 1:
                issues.append("duplicate SPDXID")
            if issues:
                row.update(status="error", reason=", ".join(issues))
            elif field not in pkg:
                row.update(status="review", reason="package field absent")
            elif not isinstance(pkg[field], str):
                row.update(status="error", reason="expected a string field")
            else:
                row.update(assess(pkg[field], rules, context))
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
    p.add_argument("mode", choices=["expr", "sbom", "compare"])
    p.add_argument("source", help="quoted expression or path to an SPDX JSON file (also .gz)")
    p.add_argument("--policy", required=True, help="JSON with arrays of exact atoms")
    p.add_argument("--candidate-policy", help="proposed policy file for compare mode")
    p.add_argument("--field", choices=["licenseConcluded", "licenseDeclared"],
                   default="licenseConcluded", help="chosen SBOM field (default: licenseConcluded)")
    p.add_argument("--json", action="store_true", help="report all evidence in JSON")
    p.add_argument("--explain", action="store_true", help="print every proof node")
    args = p.parse_args(argv)
    if (args.mode == "compare") != bool(args.candidate_policy):
        p.error("compare requires --candidate-policy, which applies only to compare")
    diff = None
    try:
        rules, policy_info = load_policy(args.policy)
        provenance = {"policy": policy_info}
        if args.mode == "expr":
            provenance["expressionSha256"] = digest(args.source.encode("utf-8"))
            rows = [assess(args.source, rules)]
        else:
            doc, source_hash = read_input(args.source)
            rows = batch(doc, args.field, rules)
            provenance["document"] = {"inputSha256": source_hash, "documentNamespace": doc.get("documentNamespace"),
                                      "SPDXID": doc.get("SPDXID"), "name": doc.get("name"),
                                      "spdxVersion": doc["spdxVersion"], "field": args.field}
            if args.mode == "compare":
                candidate_rules, candidate_info = load_policy(args.candidate_policy)
                proposed = batch(doc, args.field, candidate_rules)
                diff = compare_rows(rows, proposed)
                provenance["candidatePolicy"] = candidate_info
                rows = proposed
    except (ValueError, OSError, EOFError, RecursionError) as exc:
        print(f"licensefork: {exc}", file=sys.stderr)
        return 2
    counts = Counter(r["status"] for r in rows)
    if args.json:
        report = {"spdxList": DATA["sourceVersion"], "provenance": provenance}
        if diff is None:
            report.update(rows=rows, counts=counts)
        else:
            report["comparison"] = diff
        print(json.dumps(report, indent=2, ensure_ascii=True))
    elif diff is not None:
        print_comparison(diff)
        print("candidate counts", " ".join(f"{key}={counts[key]}" for key in (*STATUSES, "error")))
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
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
