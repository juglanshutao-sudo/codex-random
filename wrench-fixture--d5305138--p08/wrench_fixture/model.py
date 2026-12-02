"""Versioned documents; immutable model values are SI, saved normals are idempotent."""
from dataclasses import dataclass, replace
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile


class DesignError(ValueError):
    pass


def number(value, path):
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise DesignError(f"{path}: expected a number")
    value = float(value)
    if not math.isfinite(value) or abs(value) > 1e12:
        raise DesignError(f"{path}: expected a finite number with magnitude <= 1e12")
    return value


def vector(value, size, path):
    if not isinstance(value, (list, tuple)) or len(value) != size:
        raise DesignError(f"{path}: expected {size} numbers")
    return tuple(number(v, f"{path}[{i}]") for i, v in enumerate(value))


def keys(value, allowed, required, path):
    if not isinstance(value, dict):
        raise DesignError(f"{path}: expected an object")
    unknown, missing = set(value) - set(allowed), set(required) - set(value)
    if unknown:
        raise DesignError(f"{path}: unknown field(s): {', '.join(sorted(unknown))}")
    if missing:
        raise DesignError(f"{path}: missing field(s): {', '.join(sorted(missing))}")


def identifier(value, path):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}", value):
        raise DesignError(f"{path}: use 1–64 ASCII letters/digits/_.-, starting with a letter")
    return value


def name_text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 160 or any(ord(c) < 32 for c in value):
        raise DesignError("name: expected 1–160 characters without control characters")
    return value


def write_json(path, data):
    """Write an atomic complete UTF-8 JSON document, never NaN/Infinity."""
    path = Path(path)
    payload = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=".wrench-", suffix=".tmp", delete=False) as stream:
            temporary = stream.name
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and Path(temporary).exists():
            Path(temporary).unlink()


@dataclass(frozen=True)
class Contact:
    id: str
    position: tuple
    normal: tuple
    mu: float
    normal_cap: float
    enabled: bool = True

    @property
    def available(self):
        return self.enabled and self.normal_cap > 0


@dataclass(frozen=True)
class LoadCase:
    id: str
    wrench: tuple
    tolerance: tuple = (0.0, 0.0, 0.0)


@dataclass(frozen=True)
class Design:
    name: str
    contacts: tuple
    load_cases: tuple
    reference_origin: tuple = (0.0, 0.0)
    outline: tuple = ()
    description: str = ""

    @classmethod
    def from_dict(cls, data):
        keys(data, {"schema_version", "name", "units", "contacts", "load_cases", "reference_origin", "outline", "description"},
             {"schema_version", "name", "units", "contacts", "load_cases"}, "design")
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise DesignError("schema_version: only integer version 1 is supported")
        name = name_text(data["name"])
        description = data.get("description", "")
        if not isinstance(description, str) or len(description) > 4000:
            raise DesignError("description: expected text up to 4000 characters")
        units = data["units"]
        keys(units, {"position", "force", "moment"}, {"position", "force", "moment"}, "units")
        if units["position"] not in ("m", "mm") or units["force"] != "N" or units["moment"] not in ("N*m", "N*mm"):
            raise DesignError("units: supported position=m|mm, force=N, moment=N*m|N*mm")
        ls = 1.0 if units["position"] == "m" else .001
        ms = 1.0 if units["moment"] == "N*m" else .001
        origin = tuple(v * ls for v in vector(data.get("reference_origin", [0, 0]), 2, "reference_origin"))
        raw = data["contacts"]
        if not isinstance(raw, list) or not 1 <= len(raw) <= 64:
            raise DesignError("contacts: expected 1–64 contacts; all can be disabled")
        contacts, seen = [], set()
        for i, item in enumerate(raw):
            p = f"contacts[{i}]"
            keys(item, {"id", "position", "normal", "mu", "normal_cap", "enabled"}, {"id", "position", "normal", "mu", "normal_cap"}, p)
            cid = identifier(item["id"], p + ".id")
            if cid in seen:
                raise DesignError(f"{p}.id: duplicate contact '{cid}'")
            seen.add(cid)
            pos = tuple(v * ls for v in vector(item["position"], 2, p + ".position"))
            normal = vector(item["normal"], 2, p + ".normal")
            norm = math.hypot(*normal)
            if norm < 1e-12:
                raise DesignError(f"{p}.normal: nonzero direction into object is required")
            # Do not renormalize already unit-length floating values on every reopen.
            if abs(norm - 1.0) > 5e-15:
                normal = tuple(v / norm for v in normal)
            mu, cap = number(item["mu"], p + ".mu"), number(item["normal_cap"], p + ".normal_cap")
            if mu < 0 or cap < 0:
                raise DesignError(f"{p}: mu and normal_cap must be nonnegative")
            enabled = item.get("enabled", True)
            if not isinstance(enabled, bool):
                raise DesignError(f"{p}.enabled: expected true or false")
            contacts.append(Contact(cid, pos, normal, mu, cap, enabled))
        raw = data["load_cases"]
        if not isinstance(raw, list) or not 1 <= len(raw) <= 128:
            raise DesignError("load_cases: expected 1–128 cases")
        cases, seen = [], set()
        for i, item in enumerate(raw):
            p = f"load_cases[{i}]"
            keys(item, {"id", "wrench", "tolerance"}, {"id", "wrench"}, p)
            cid = identifier(item["id"], p + ".id")
            if cid in seen:
                raise DesignError(f"{p}.id: duplicate case '{cid}'")
            seen.add(cid)
            w = vector(item["wrench"], 3, p + ".wrench")
            tol = vector(item.get("tolerance", [0, 0, 0]), 3, p + ".tolerance")
            if min(tol) < 0:
                raise DesignError(f"{p}.tolerance: half-widths must be nonnegative")
            cases.append(LoadCase(cid, (w[0], w[1], w[2] * ms), (tol[0], tol[1], tol[2] * ms)))
        raw = data.get("outline", [])
        if not isinstance(raw, list) or (raw and not 3 <= len(raw) <= 200):
            raise DesignError("outline: expected no vertices or 3–200 display-only vertices")
        outline = tuple(tuple(v * ls for v in vector(p, 2, f"outline[{i}]")) for i, p in enumerate(raw))
        return cls(name, tuple(contacts), tuple(cases), origin, outline, description)

    @classmethod
    def load(cls, path):
        def pairs(items):
            result = {}
            for key, value in items:
                if key in result:
                    raise DesignError(f"duplicate JSON key '{key}'")
                result[key] = value
            return result
        def constant(value):
            raise DesignError(f"JSON constant {value} is not finite")
        try:
            path = Path(path)
            if path.stat().st_size > 2_000_000:
                raise DesignError("design file exceeds 2 MB")
            data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_constant=constant)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise DesignError(f"cannot read design '{path}': {exc}") from exc
        return cls.from_dict(data)

    def to_dict(self):
        return {"schema_version": 1, "name": self.name, "description": self.description,
                "units": {"position": "m", "force": "N", "moment": "N*m"}, "reference_origin": list(self.reference_origin),
                "outline": [list(p) for p in self.outline],
                "contacts": [{"id": c.id, "position": list(c.position), "normal": list(c.normal), "mu": c.mu,
                              "normal_cap": c.normal_cap, "enabled": c.enabled} for c in self.contacts],
                "load_cases": [{"id": c.id, "wrench": list(c.wrench), "tolerance": list(c.tolerance)} for c in self.load_cases]}

    def save(self, path):
        write_json(path, self.to_dict())

    @property
    def digest(self):
        data = json.dumps(self.to_dict(), ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(data.encode("utf-8")).hexdigest()

    def case(self, case_id=None):
        for case in self.load_cases:
            if case_id is None or case.id == case_id:
                return case
        raise DesignError(f"unknown case '{case_id}'; available: {', '.join(c.id for c in self.load_cases)}")

    def edited(self, *, disable=(), enable=(), mu=None, caps=None, name=None, positions=None, normals=None):
        mu, caps = mu or {}, caps or {}
        positions, normals = positions or {}, normals or {}
        unknown = (set(disable) | set(enable) | set(mu) | set(caps) | set(positions) | set(normals)) - {c.id for c in self.contacts}
        if unknown:
            raise DesignError(f"unknown contact(s): {', '.join(sorted(unknown))}")
        if set(disable) & set(enable):
            raise DesignError("a contact cannot be both enabled and disabled")
        contacts = []
        for c in self.contacts:
            friction, cap = number(mu.get(c.id, c.mu), "mu"), number(caps.get(c.id, c.normal_cap), "cap")
            if min(friction, cap) < 0:
                raise DesignError("friction and normal caps must be nonnegative")
            position = vector(positions.get(c.id, c.position), 2, "position in m")
            normal = vector(normals.get(c.id, c.normal), 2, "normal")
            norm = math.hypot(*normal)
            if norm < 1e-12:
                raise DesignError("normal: nonzero direction into object is required")
            if abs(norm - 1) > 5e-15:
                normal = tuple(value / norm for value in normal)
            contacts.append(replace(c, position=position, normal=normal, mu=friction, normal_cap=cap,
                                    enabled=False if c.id in disable else True if c.id in enable else c.enabled))
        return replace(self, contacts=tuple(contacts), name=name_text(name) if name is not None else self.name)
