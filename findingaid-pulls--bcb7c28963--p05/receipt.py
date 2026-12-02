"""Bind a saved worksheet to its exact input and replay its selection policy."""
import hashlib
import itertools
import json

from findingaid import FindingAid, Problem, make_slip


class FingerprintReader:
    """Hash the same stream of bytes consumed by the XML parser."""
    def __init__(self, stream):
        self.stream = stream
        self.hash = hashlib.sha256()

    def read(self, size=-1):
        data = self.stream.read(size)
        self.hash.update(data)
        return data


def read_inventory(path):
    with path.open("rb") as stream:
        reader = FingerprintReader(stream)
        aid = FindingAid(reader)
    return aid, reader.hash.hexdigest()


def issue(aid, fingerprint, selectors, *, exact, trust_labels):
    slip = make_slip(aid, selectors, exact=exact, trust_labels=trust_labels)
    slip["receipt"] = {"version": 1, "xml_sha256": fingerprint, "exact": exact,
                       "trust_series_labels": trust_labels}
    return slip


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Problem("INVALID_RECEIPT", f"Duplicate JSON property {key!r}.")
        result[key] = value
    return result


def validate_options(slip):
    if not isinstance(slip, dict) or slip.get("schema") != "findingaid-pulls/1":
        raise Problem("INVALID_RECEIPT", "Expected a Finding Aid Pulls JSON worksheet.")
    options = slip.get("receipt")
    if not isinstance(options, dict) or type(options.get("version")) is not int or options["version"] != 1:
        raise Problem("INVALID_RECEIPT", "Export with pull --format json using a version with receipt support.")
    if any(type(options.get(k)) is not bool for k in ("exact", "trust_series_labels")):
        raise Problem("INVALID_RECEIPT", "Selection policy must contain two boolean values.")
    digest = options.get("xml_sha256")
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise Problem("INVALID_RECEIPT", "Expected an XML SHA-256 fingerprint.")
    selectors = slip.get("selections")
    if not isinstance(selectors, list) or not selectors or not all(isinstance(s, str) and s for s in selectors):
        raise Problem("INVALID_RECEIPT", "Expected at least one component selector.")
    return options, selectors


def differences(saved, current, path=""):
    if type(saved) is type(current):
        if isinstance(current, dict):
            for key in dict.fromkeys([*current, *saved]):
                child = f"{path}/{key}"
                if key not in current:
                    yield f"{child}: present only on saved worksheet"
                elif key not in saved:
                    yield f"{child}: missing from saved worksheet"
                else:
                    yield from differences(saved[key], current[key], child)
            return
        if isinstance(current, list):
            if len(saved) != len(current):
                yield f"{path}: saved count {len(saved)}, current count {len(current)}"
            for i, (old, new) in enumerate(zip(saved, current)):
                yield from differences(old, new, f"{path}/{i}")
            return
        if current == saved:
            return
    def preview(value):
        return json.dumps(value, ensure_ascii=False)[:160]
    yield f"{path}: saved {preview(saved)}, current {preview(current)}"


def recheck(aid, fingerprint, path):
    try:
        with path.open(encoding="utf-8") as stream:
            saved = json.load(stream, object_pairs_hook=unique_keys)
        options, selectors = validate_options(saved)
        current = issue(aid, fingerprint, selectors, exact=options["exact"],
                        trust_labels=options["trust_series_labels"])
        changed = list(itertools.islice(differences(saved, current), 13))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise Problem("INVALID_RECEIPT", str(error)) from error
    if changed:
        lines = ["WORKSHEET CHANGED"]
        if fingerprint != options["xml_sha256"]:
            lines.append(f"XML SHA-256: saved {options['xml_sha256']}, current {fingerprint}")
        lines.extend(changed[:12])
        if len(changed) > 12:
            lines.append("(additional changes omitted; generate a current sheet for comparison)")
        return 3, "\n".join(lines) + "\n"
    outcome = "REVIEW NEEDED" if saved["issues"] else "READY FOR STAFF REVIEW"
    return (2 if saved["issues"] else 0,
            f"WORKSHEET MATCHES — {outcome}\nXML SHA-256: {fingerprint}\n"
            f"Physical pulls: {len(saved['pulls'])} | Unresolved: {len(saved['issues'])}\n")
