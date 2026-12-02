"""Compare policy effects on two evaluations of the same ordered package table."""

from collections import Counter


def changes_in_proof(before, after, atoms, choices):
    """Both trees parse the same source expression and use identical coordinates."""
    if before["kind"] == "atom":
        if (before["status"], before["reason"]) != (after["status"], after["reason"]):
            def evidence(node):
                return {key: node[key] for key in ("status", "reason", "rule", "binding") if key in node}
            atoms.append({"atom": before["atom"], "span": before["span"],
                          "baseline": evidence(before), "candidate": evidence(after)})
        return
    if before["kind"] == "OR" and before["selectable"] != after["selectable"]:
        def options(node):
            return {"selectable": node["selectable"], "chosen": node.get("choice")}
        choices.append({"span": before["span"], "baseline": options(before), "candidate": options(after)})
    for old, new in zip(before["children"], after["children"]):
        changes_in_proof(old, new, atoms, choices)


def compare_rows(baseline, candidate):
    changes, errors = [], []
    for old, new in zip(baseline, candidate):
        package = {k: new[k] for k in ("package", "spdx_id", "pointer", "expression") if k in new}
        if new["status"] == "error":
            errors.append({**package, "reason": new["reason"], "span": new.get("span")})
            continue
        atoms, choices = [], []
        if "proof" in old:
            changes_in_proof(old["proof"], new["proof"], atoms, choices)
        if atoms or choices or old["status"] != new["status"]:
            changes.append({**package, "baseline": {"status": old["status"], "witness": old.get("witness", [])},
                            "candidate": {"status": new["status"], "witness": new.get("witness", [])},
                            "atoms": atoms, "choices": choices})
    return {"packages": len(candidate), "changed": len(changes), "unchanged": len(candidate)-len(changes)-len(errors),
            "errors": errors, "changes": changes,
            "baselineCounts": Counter(r["status"] for r in baseline),
            "candidateCounts": Counter(r["status"] for r in candidate)}


def print_comparison(diff):
    print(f"{diff['packages']} packages: {diff['changed']} changed, {diff['unchanged']} unchanged, "
          f"{len(diff['errors'])} input errors")
    for change in diff["changes"]:
        print(f"{change['package']} ({change['spdx_id']}) {change['pointer']}  "
              f"{change['baseline']['status']} -> {change['candidate']['status']}")
        for atom in change["atoms"]:
            before, after = atom["baseline"], atom["candidate"]
            print(f"  {atom['span']} {atom['atom']}: {before['status']} ({before['reason']}, {before.get('rule','—')})"
                  f" -> {after['status']} ({after['reason']}, {after.get('rule','—')})")
        for choice in change["choices"]:
            print(f"  OR {choice['span']}: {choice['baseline']} -> {choice['candidate']}")
    for error in diff["errors"]:
        print(f"ERROR {error['pointer']} {error['reason']}")
