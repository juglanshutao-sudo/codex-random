"""Read the BEXT columns of a BWF MetaEdit CORE CSV without opening its file paths."""
import csv
from decimal import Decimal
import re


BEXT = {
    "Description": "description", "Originator": "originator", "OriginationDate": "origination_date",
    "OriginationTime": "origination_time", "TimeReference": "time_reference", "BextVersion": "bext_version",
    "UMID": "umid", "CodingHistory": "coding_history",
}
LOUDNESS = ("LoudnessValue", "LoudnessRange", "MaxTruePeakLevel", "MaxMomentaryLoudness", "MaxShortTermLoudness")
JOIN = ("FileName", "OriginatorReference")


def normalize(column, value):
    if column == "CodingHistory":
        return value.replace("\r\n", "\n").replace("\r", "\n")
    if not value:
        return ""
    if column == "UMID":
        compact = value.replace("-", "").lower()
        if len(compact) not in (64, 128) or not re.fullmatch("[0-9a-f]+", compact):
            raise ValueError("invalid CORE UMID")
        return compact.ljust(128, "0") if int(compact, 16) else ""
    if column in ("TimeReference", "BextVersion"):
        limit = 2 if column == "BextVersion" else (1 << 64) - 1
        if not re.fullmatch("[0-9]{1,20}", value) or int(value) > limit:
            raise ValueError(f"invalid CORE {column}")
        return str(int(value))
    if column in LOUDNESS:
        if not re.fullmatch(r"[+-]?[0-9]{1,3}(\.[0-9]{1,2})?", value):
            raise ValueError(f"invalid CORE {column} (expected hundredths)")
        scaled = int(Decimal(value) * 100)
        if not -32768 <= scaled < 32767:
            raise ValueError(f"out-of-range CORE {column}")
        return f"{Decimal(scaled) / 100:.2f}"
    return value


def load(path, expected_ids):
    """A complete identity join avoids silently dropping misspelled or absent records."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not set(JOIN).issubset(fields):
            raise ValueError("CORE requires unique headers including FileName and OriginatorReference")
        checked = [name for name in fields if name in BEXT or name in LOUDNESS]
        if not checked:
            raise ValueError("CORE contains no supported BEXT columns")
        unchecked = [name for name in fields if name not in JOIN and name not in checked]
        records = {}
        for row in reader:
            # BWF MetaEdit 26.08.1 omits the last unused INFO column on export.
            # Missing compared cells would turn truncated rows into false empty assertions.
            if None in row or any(row[name] is None for name in (*JOIN, *checked)):
                raise ValueError(f"malformed CORE record ending at line {reader.line_num}")
            ref, label = row["OriginatorReference"], row["FileName"]
            if not ref.strip() or ref in records or not label.strip():
                raise ValueError(f"blank CORE locator/reference or duplicate reference at line {reader.line_num}")
            try:
                values = {key: normalize(key, row[key]) for key in checked}
            except ValueError as exc:
                raise ValueError(f"CORE {ref!r}: {exc}") from exc
            records[ref] = (label, values)
        if records.keys() != expected_ids:
            absent = sorted(expected_ids - records.keys())
            extra = sorted(records.keys() - expected_ids)
            raise ValueError(f"CORE identity coverage mismatch; missing={absent!r}, extra={extra!r}")
        return records, {"checked_columns": checked, "unchecked_columns": unchecked, "rows": len(records)}


def differences(record, actual):
    label, values = record
    loud = actual["loudness_raw"].split(",") if actual["loudness_raw"] else []
    delta = {}
    for col, expected in values.items():
        if col in LOUDNESS:
            raw = int(loud[LOUDNESS.index(col)]) if loud else 32767
            observed = "" if raw == 32767 else f"{Decimal(raw) / 100:.2f}"
        else:
            observed = normalize(col, actual[BEXT[col]])
        if expected != observed:
            delta[col] = {"expected": expected, "observed": observed}
    return {"file_name": label, "differences": delta}
