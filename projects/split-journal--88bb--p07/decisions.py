"""Check review decisions against their original input, options and eligible transfer legs."""
import json


def distinct_keys(items):
    fields = {}
    for key, value in items:
        if key in fields:
            raise ValueError(f"duplicate decision file key {key!r}")
        fields[key] = value
    return fields


def load_decisions(path, digest, policy):
    doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct_keys)
    expected = {"input_sha256", "policy", "pairs"}
    if not isinstance(doc, dict) or doc.keys() != expected:
        raise ValueError("decisions must contain input_sha256, policy and pairs")
    if doc["input_sha256"] != digest:
        raise ValueError("decision digest differs from the input bytes")
    if json.dumps(doc["policy"], sort_keys=True) != json.dumps(policy, sort_keys=True):
        raise ValueError("decision policy differs from current options")
    if not isinstance(doc["pairs"], list):
        raise ValueError("decision pairs must be a list")
    return doc["pairs"]


def confirm(choices, legs, ordinals, days):
    by_id = {leg["id"]: leg for leg in legs}
    used = set()
    pairs = []
    for idx, row in enumerate(choices, 1):
        if not isinstance(row, dict) or row.keys() != {"legs","reason"}:
            raise ValueError(f"decision {idx} requires legs and reason")
        ids, reason = row["legs"], row["reason"]
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"decision {idx} requires a nonempty reason")
        if not isinstance(ids, list) or len(ids) != 2 or not all(isinstance(i, str) for i in ids):
            raise ValueError(f"decision {idx} must specify two leg IDs")
        if any(i not in by_id for i in ids):
            raise ValueError(f"unknown leg ID in decision {idx}")
        if set(ids) & used or ids[0] == ids[1]:
            raise ValueError(f"leg reuse in decision {idx}")
        a, b = [by_id[i] for i in ids]
        gap = abs(ordinals[ids[0]] - ordinals[ids[1]])
        valid = (a.get("status") != "withheld" and b.get("status") != "withheld" and
                 a["account"] == b["target"] and a["target"] == b["account"] and
                 a["amount_cents"] == -b["amount_cents"] and gap <= days)
        if not valid:
            raise ValueError(f"legs in decision {idx} are not eligible counterparts")
        a["status"] = b["status"] = "matched"
        used.update(ids)
        pairs.append({"legs": ids, "method": "manual", "reason": reason.strip(), "gap_days": gap})
    return pairs
