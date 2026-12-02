"""Validate the declared camera profile and retain per-card normalization evidence."""
import json
import re
from decimal import Decimal
from pathlib import Path

COMMON = ("detector", "width", "height", "bin_x", "bin_y", "gain", "offset")
FIELDS = {
    "dark": COMMON + ("exposure_s", "temperature_C"),
    "flat": COMMON + ("filter", "train"),
    "bias": COMMON,
}
VARIABLE = {"exposure_s", "temperature_C"}
PROFILE_FIELDS = (set(COMMON) - {"width", "height"}) | VARIABLE | {"kind", "filter", "train"}
OPTIONAL_MATCH_FIELDS = ("roi_x", "roi_y", "readout_mode")

def match_fields(kind, profile):
    return FIELDS[kind] + tuple(f for f in OPTIONAL_MATCH_FIELDS if f in profile["aliases"])


FACT_UNITS = {"exposure_s": {"s", "ms", "us"}, "temperature_C": {"c", "k"}}
NUMBER = re.compile(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eEdD][+-]?\d+)?)\s*([a-zA-Z]*)")


def canonical_number(number):
    if number == 0:
        return "0"
    text = format(number, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def number_parts(text):
    m = NUMBER.fullmatch(text.strip())
    if not m:
        raise ValueError("invalid number or unit")
    value = Decimal(m[1].upper().replace("D", "E"))
    if abs(value.as_tuple().exponent) > 100 or len(value.as_tuple().digits) > 20:
        raise ValueError("number outside supported precision")
    return value, m[2].lower()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate profile key " + key)
        result[key] = value
    return result


def load_profile(path):
    p = json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique_object,
                   parse_float=str)
    required = {"name", "required", "aliases", "units", "types", "filters", "tolerances", "unknown_labels"}
    if not isinstance(p, dict) or set(p) != required or not isinstance(p["name"], str) or not p["name"].strip():
        raise ValueError("expected named profile with keys " + ", ".join(sorted(required)))
    if (not isinstance(p["required"], list) or not p["required"]
        or not all(isinstance(k, str) and k in FIELDS for k in p["required"])
        or len(set(p["required"])) != len(p["required"])):
        raise ValueError("required must list unique master types (dark, flat, bias)")
    if not isinstance(p["unknown_labels"], list) or not all(
        isinstance(label, str) and label.strip() for label in p["unknown_labels"]
    ):
        raise ValueError("unknown_labels must be an array of nonempty sentinel labels")
    p["unknown_labels"] = sorted({label.strip().casefold() for label in p["unknown_labels"]})
    aliases = p["aliases"]
    if not isinstance(aliases, dict) or not PROFILE_FIELDS <= set(aliases) <= PROFILE_FIELDS | set(OPTIONAL_MATCH_FIELDS):
        raise ValueError("aliases must define " + ", ".join(sorted(PROFILE_FIELDS)))
    if ("roi_x" in aliases) != ("roi_y" in aliases):
        raise ValueError("declare both ROI origin axes or neither")
    keys = {"NAXIS1", "NAXIS2"}
    for names in aliases.values():
        if not isinstance(names, list) or not names:
            raise ValueError("expected nonempty alias lists")
        for name in names:
            if not isinstance(name, str) or not re.fullmatch(r"[A-Z0-9_-]{1,8}", name) or name in keys:
                raise ValueError("invalid or repeated FITS card alias " + str(name))
            keys.add(name)
    units = p["units"]
    if not isinstance(units, dict) or set(units) != {k for f in VARIABLE for k in aliases[f]}:
        raise ValueError("declare a unit for every exposure and temperature alias")
    for field in VARIABLE:
        for key in aliases[field]:
            if not isinstance(units[key], str) or units[key].lower() not in FACT_UNITS[field]:
                raise ValueError("invalid native unit for " + key)
    for key in ["filters", "types"]:
        mapping = p[key]
        if not isinstance(mapping, dict) or not mapping:
            raise ValueError("expected mappings in " + key)
        fixed = {}
        for label, result in mapping.items():
            label = label.strip().casefold()
            if not label or label in fixed or not isinstance(result, str) or not result.strip():
                raise ValueError("empty or duplicate normalized label in " + key)
            fixed[label] = result.strip()
        p[key] = fixed
    if set(p["types"].values()) - (set(FIELDS) | {"light"}):
        raise ValueError("types maps labels to light/dark/flat/bias")
    if not isinstance(p["tolerances"], dict) or set(p["tolerances"]) != VARIABLE:
        raise ValueError("expected exposure_s and temperature_C tolerances")
    for key, tol in p["tolerances"].items():
        n, unit = number_parts(str(tol))
        if n < 0 or unit:
            raise ValueError("tolerances must be non-negative in specified units")
        p["tolerances"][key] = canonical_number(n)
    return p


def normalize(field, key, raw, profile):
    raw = raw.strip()
    if not raw:
        raise ValueError("blank")
    if raw.casefold() in profile["unknown_labels"]:
        raise ValueError("profile unknown sentinel")
    if field in {"kind", "filter"}:
        mapping = profile["types" if field == "kind" else "filters"]
        if raw.casefold() not in mapping:
            raise ValueError("unmapped profile label")
        return mapping[raw.casefold()]
    if field in {"detector", "train", "readout_mode"}:
        if raw.endswith("&"):
            raise ValueError("continued long string unsupported")
        return raw
    value, suffix = number_parts(raw)
    if field in VARIABLE:
        unit = suffix or profile["units"][key].lower()
        if unit not in FACT_UNITS[field]:
            raise ValueError("unsupported unit")
        if field == "exposure_s":
            if value < 0:
                raise ValueError("negative exposure")
            value /= {"s": 1, "ms": 1000, "us": 1000000}[unit]
        elif unit == "k":
            if value < 0:
                raise ValueError("negative kelvin")
            value -= Decimal("273.15")
    elif suffix:
        raise ValueError("unexpected unit")
    if field in {"width","height","bin_x","bin_y"} and (value < 1 or value != value.to_integral_value()):
        raise ValueError("expected a positive integer")
    if field in {"roi_x","roi_y"} and (value < 0 or value != value.to_integral_value()):
        raise ValueError("expected a non-negative integer detector origin")
    return canonical_number(value)


def extract(cards, profile):
    facts = {}
    for field, keys in {**profile["aliases"], "width": ["NAXIS1"], "height": ["NAXIS2"]}.items():
        sources, values, failures = [], set(), []
        for key in keys:
            for raw in cards.get(key, []):
                obs = {"card": key, "raw": raw}
                try:
                    obs["normalized"] = normalize(field, key, raw, profile)
                    values.add(obs["normalized"])
                except ValueError as exc:
                    obs["error"] = str(exc)
                    failures.append(obs["error"])
                sources.append(obs)
        state = "absent" if not sources else "invalid" if failures else "conflict" if len(values) > 1 else "known"
        facts[field] = {"state": state, "value": next(iter(values)) if state == "known" else None,
                        "observations": sources}
    return facts
