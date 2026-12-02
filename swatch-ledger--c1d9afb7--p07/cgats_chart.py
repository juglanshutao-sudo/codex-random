"""Read the single-table ISO28178 / CGATS.17 layout used by Fogra reference charts."""
import re
import shlex

SIGNATURES = {"ISO28178", "CGATS.17"}
ILLUMINANTS = {"A", "C", "D50", "D55", "D65", "D75", "E", "F2", "F7", "F11"}
FIELDS = {"SAMPLE_ID": "patch_id", "LAB_L": "L", "LAB_A": "a", "LAB_B": "b"}
METADATA = {"ORIGINATOR", "DESCRIPTOR", "CREATED", "INSTRUMENTATION", "PRINT_CONDITIONS",
            "NUMBER_OF_FIELDS", "NUMBER_OF_SETS"}


def conditions_from_instrumentation(text):
    conditions = {}
    for clause in text.lower().split(","):
        clause = " ".join(clause.split())
        if clause.upper() in ILLUMINANTS:
            key, value = "illuminant", clause.upper()
        elif match := re.fullmatch(r"(2|10) degrees?(?: observer)?", clause):
            key, value = "observer", match[1]
        elif match := re.fullmatch(r"geometry (45/0|0/45|d/8|8/d)", clause):
            key, value = "geometry", match[1]
        elif match := re.fullmatch(r"(white|black) backing", clause):
            key, value = "backing", match[1]
        elif re.fullmatch(r"no polari[sz]ation filter", clause):
            key, value = "polarization", "none"
        elif match := re.fullmatch(r"(?:measurement mode )?(m[0-3])", clause):
            key, value = "measurement_mode", match[1]
        elif clause == "according to iso 13655":
            continue
        else:
            raise ValueError(f"unsupported INSTRUMENTATION clause: {clause!r}")
        if key in conditions:
            raise ValueError(f"duplicate {key} in INSTRUMENTATION")
        conditions[key] = value
    for key in ("illuminant", "observer"):
        if key not in conditions:
            raise ValueError(f"INSTRUMENTATION missing {key}")
    return conditions


def read_table(text):
    state = "signature"
    signature = None
    metadata = {}
    headers = []
    values = []
    for line_number, line in enumerate(text.splitlines(), 1):
        try:
            words = shlex.split(line, comments=True, posix=True)
        except ValueError as exc:
            raise ValueError(f"line {line_number}: {exc}") from exc
        if not words:
            continue
        head = words[0]
        where = f"line {line_number}"
        if state == "signature":
            if len(words) != 1 or head not in SIGNATURES:
                raise ValueError(f"{where}: unsupported CGATS signature")
            signature, state = head, "headers"
        elif state == "fields":
            if words == ["END_DATA_FORMAT"]:
                state = "after_fields"
            else:
                headers.extend(words)
        elif state == "data":
            if words == ["END_DATA"]:
                state = "complete"
            else:
                if len(words) != len(headers):
                    raise ValueError(f"{where}: expected {len(headers)} data fields, got {len(words)}")
                values.append((line_number, words))
        elif state == "complete":
            raise ValueError(f"{where}: unexpected data after END_DATA")
        elif state == "headers" and words == ["BEGIN_DATA_FORMAT"]:
            state = "fields"
        elif state == "after_fields" and words == ["BEGIN_DATA"]:
            state = "data"
        elif head in METADATA and len(words) == 2:
            if head in metadata:
                raise ValueError(f"{where}: duplicate {head}")
            metadata[head] = words[1]
        else:
            raise ValueError(f"{where}: unsupported header or misplaced section {head!r}")
    if state != "complete":
        raise ValueError("incomplete table: expected data format, data and END_DATA")
    for key, actual in (("NUMBER_OF_FIELDS", len(headers)), ("NUMBER_OF_SETS", len(values))):
        count = metadata.get(key, "")
        if not re.fullmatch(r"[0-9]+", count) or int(count) != actual:
            raise ValueError(f"{key} missing or inconsistent with {actual}")
    if len(set(headers)) != len(headers):
        raise ValueError("duplicate CGATS data field")
    missing = FIELDS.keys() - set(headers)
    if missing:
        raise ValueError(f"missing CGATS fields: {', '.join(sorted(missing))}")
    if "INSTRUMENTATION" not in metadata:
        raise ValueError("missing INSTRUMENTATION")
    conditions = conditions_from_instrumentation(metadata["INSTRUMENTATION"])
    columns = [*FIELDS.values(), *conditions]
    indices = [headers.index(field) for field in FIELDS]
    records = ((n, [*(row[i] for i in indices), *conditions.values()]) for n, row in values)
    return columns, records, {"format": signature, "metadata": metadata}
