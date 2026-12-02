"""Readable, validated score data; no solver or renderer state is persisted here."""
from __future__ import annotations
import copy
import json
import math
import re
from pathlib import Path

SCHEMA = "pinjoint-score/v1"
CURVES = {"linear", "smooth", "smoother", "hold"}

class ScoreError(ValueError):
    pass


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ScoreError(f"{label}: expected a finite number")
    return float(value)


def vector(value, label, size=2):
    if not isinstance(value, list) or len(value) != size:
        raise ScoreError(f"{label}: expected {size} numbers")
    return [number(x, f"{label}[{i}]") for i, x in enumerate(value)]


def _keys(keys, label, duration, dimensions):
    if not isinstance(keys, list) or not keys:
        raise ScoreError(f"{label}: at least one keyframe is required")
    previous = -1.0
    for i, key in enumerate(keys):
        if not isinstance(key, dict):
            raise ScoreError(f"{label}[{i}]: expected an object")
        t = number(key.get("time"), f"{label}[{i}].time")
        if not 0 <= t <= duration or t <= previous:
            raise ScoreError(f"{label}: key times must be unique, increasing and in [0, duration]")
        previous = t
        if dimensions == 1:
            number(key.get("value"), f"{label}[{i}].value")
        else:
            vector(key.get("value"), f"{label}[{i}].value", dimensions)
        if key.get("curve", "smooth") not in CURVES:
            raise ScoreError(f"{label}[{i}].curve: choose {', '.join(sorted(CURVES))}")
    if keys[0]["time"] != 0:
        raise ScoreError(f"{label}: first keyframe must be at time 0")


def validate(score):
    if not isinstance(score, dict) or score.get("schema") != SCHEMA:
        raise ScoreError(f"schema must be {SCHEMA!r}")
    for field in ("title", "author"):
        if field in score and not isinstance(score[field], str):
            raise ScoreError(f"{field}: expected text")
    duration = number(score.get("duration"), "duration")
    fps = number(score.get("fps"), "fps")
    if not 0 < duration <= 3600:
        raise ScoreError("duration: must be > 0 and <= 3600 seconds")
    if not 1 <= fps <= 120 or int(fps) != fps:
        raise ScoreError("fps: expected an integer between 1 and 120")
    rig = score.get("rig")
    if not isinstance(rig, dict) or not isinstance(rig.get("chains"), dict) or not rig["chains"]:
        raise ScoreError("rig.chains: at least one named chain is required")
    if len(rig["chains"]) > 32:
        raise ScoreError("rig.chains: maximum 32 chains")
    for name, c in rig["chains"].items():
        if not isinstance(name, str) or not name or not isinstance(c, dict):
            raise ScoreError("chain names must be nonempty strings with object values")
        number(c.get("depth", 0), f"{name}.depth")
        if not isinstance(c.get("color", "near"), str):
            raise ScoreError(f"{name}.color: expected a palette role or #RRGGBB")
        col = c.get("color", "near")
        if col.startswith("#") and not re.fullmatch(r"#[0-9a-fA-F]{6}", col):
            raise ScoreError(f"{name}.color: invalid #RRGGBB color")
        vector(c.get("anchor"), f"{name}.anchor")
        lengths = c.get("lengths")
        if not isinstance(lengths, list) or not 1 <= len(lengths) <= 20:
            raise ScoreError(f"{name}.lengths: expected 1–20 positive lengths")
        if any(number(x, f"{name}.lengths") <= 0 for x in lengths):
            raise ScoreError(f"{name}.lengths: all lengths must be positive")
        rest = vector(c.get("rest"), f"{name}.rest", len(lengths))
        limits = c.get("limits")
        if not isinstance(limits, list) or len(limits) != len(lengths):
            raise ScoreError(f"{name}.limits: one [min, max] pair per link is required")
        for i, lim in enumerate(limits):
            lo, hi = vector(lim, f"{name}.limits[{i}]")
            if lo > hi or hi - lo > 360 or not -720 <= lo <= hi <= 720:
                raise ScoreError(f"{name}.limits[{i}]: ordered range of at most 360°, within [-720,720]")
            if not lo <= rest[i] <= hi:
                raise ScoreError(f"{name}.rest[{i}]: rest angle lies outside its limit")
        if number(c.get("width", 0.13), f"{name}.width") <= 0:
            raise ScoreError(f"{name}.width: must be positive")
        if c.get("tip", "round") not in {"round", "hand", "foot", "none"}:
            raise ScoreError(f"{name}.tip: choose round, hand, foot or none")
    for key, default in (("head_radius", .205), ("torso_height", .82)):
        if not 0 < number(rig.get(key, default), f"rig.{key}") <= 10:
            raise ScoreError(f"rig.{key}: must be positive and <= 10")
    tracks = score.get("tracks")
    if not isinstance(tracks, dict):
        raise ScoreError("tracks: root, rotation and targets are required")
    _keys(tracks.get("root"), "tracks.root", duration, 2)
    _keys(tracks.get("rotation"), "tracks.rotation", duration, 1)
    targets = tracks.get("targets")
    if not isinstance(targets, dict) or set(targets) != set(rig["chains"]):
        raise ScoreError("tracks.targets: names must exactly match rig.chains")
    for name, keys in targets.items():
        _keys(keys, f"targets.{name}", duration, 2)
    policy = score.get("contact_priority", "pins-first")
    if policy not in {"pins-first", "root-first"}:
        raise ScoreError("contact_priority: choose pins-first or root-first")
    contacts = score.get("contacts", [])
    if not isinstance(contacts, list):
        raise ScoreError("contacts: expected a list")
    for i, c in enumerate(contacts):
        if not isinstance(c, dict) or c.get("chain") not in rig["chains"]:
            raise ScoreError(f"contacts[{i}]: unknown chain")
        start, end = number(c.get("start"), "contact.start"), number(c.get("end"), "contact.end")
        if not 0 <= start < end <= duration:
            raise ScoreError(f"contacts[{i}]: require 0 <= start < end <= duration")
        vector(c.get("point"), f"contacts[{i}].point")
        for old in contacts[:i]:
            if c["chain"] == old["chain"] and max(start, old["start"]) < min(end, old["end"]):
                raise ScoreError(f"contacts[{i}]: overlapping contacts on {c['chain']}")
    stage = score.get("stage", {})
    if not isinstance(stage, dict):
        raise ScoreError("stage: expected an object")
    if "subtitle" in stage and not isinstance(stage["subtitle"], str):
        raise ScoreError("stage.subtitle: expected text")
    if "show_title" in stage and not isinstance(stage["show_title"], bool):
        raise ScoreError("stage.show_title: expected true or false")
    if not isinstance(stage.get("props", []), list):
        raise ScoreError("stage.props: expected a list")
    if not isinstance(score.get("cues", []), list):
        raise ScoreError("cues: expected a list")
    bounds = vector(stage.get("bounds", [-2.7, -0.4, 2.7, 3.7]), "stage.bounds", 4)
    if bounds[0] >= bounds[2] or bounds[1] >= bounds[3]:
        raise ScoreError("stage.bounds: require xmin < xmax and ymin < ymax")
    for dim, default in (("width", 1000), ("height", 720)):
        v = number(stage.get(dim, default), f"stage.{dim}")
        if int(v) != v or not 240 <= v <= 4096:
            raise ScoreError(f"stage.{dim}: expected integer 240–4096")
    if stage.get("palette", "paper") not in {"paper", "shadow", "blueprint"}:
        raise ScoreError("stage.palette: choose paper, shadow or blueprint")
    if stage.get("backdrop", "arch") not in {"arch", "sun", "plain"}:
        raise ScoreError("stage.backdrop: choose arch, sun or plain")
    grain = number(stage.get("grain", 0.35), "stage.grain")
    if not 0 <= grain <= 1:
        raise ScoreError("stage.grain: must be between 0 and 1")
    for i, prop in enumerate(stage.get("props", [])):
        if not isinstance(prop, dict) or prop.get("shape") not in {"circle", "diamond", "box"}:
            raise ScoreError(f"stage.props[{i}]: shape must be circle, diamond or box")
        col = prop.get("color", "accent")
        if not isinstance(col, str) or (col.startswith("#") and not re.fullmatch(r"#[0-9a-fA-F]{6}", col)):
            raise ScoreError(f"stage.props[{i}].color: expected palette role or #RRGGBB")
        vector(prop.get("position"), f"stage.props[{i}].position")
        if number(prop.get("size", 0.2), f"stage.props[{i}].size") <= 0:
            raise ScoreError("prop.size must be positive")
        if "attach" in prop and prop["attach"] not in rig["chains"]:
            raise ScoreError(f"stage.props[{i}].attach: unknown chain")
    for i, cue in enumerate(score.get("cues", [])):
        if not isinstance(cue, dict) or not isinstance(cue.get("label"), str):
            raise ScoreError(f"cues[{i}]: label and time required")
        if not 0 <= number(cue.get("time"), "cue.time") <= duration:
            raise ScoreError(f"cues[{i}].time: outside duration")
    return score


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            value = json.load(f, parse_constant=lambda x: (_ for _ in ()).throw(ScoreError(f"Invalid number {x}")))
    except OSError as e:
        raise ScoreError(f"Cannot read {path}: {e.strerror}") from e
    except json.JSONDecodeError as e:
        raise ScoreError(f"{path}:{e.lineno}:{e.colno}: {e.msg}") from e
    # Every export's recipe.json is the original score, so it reopens directly.
    return validate(value)


def save(score, path, *, overwrite=False):
    validate(score)
    path = Path(path)
    if path.exists() and not overwrite:
        raise ScoreError(f"{path} already exists; choose another output or pass --force")
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(score, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def interpolate(keys, t):
    if t <= keys[0]["time"]:
        return copy.deepcopy(keys[0]["value"])
    for a, b in zip(keys, keys[1:]):
        if t < b["time"]:
            u = (t - a["time"]) / (b["time"] - a["time"])
            curve = a.get("curve", "smooth")
            if curve == "hold":
                u = 0.0
            elif curve == "smooth":
                u = u * u * (3 - 2 * u)
            elif curve == "smoother":
                u = u ** 3 * (10 + u * (-15 + 6 * u))
            av, bv = a["value"], b["value"]
            if isinstance(av, list):
                return [(1 - u) * x + u * y for x, y in zip(av, bv)]
            return (1 - u) * av + u * bv
    return copy.deepcopy(keys[-1]["value"])


def active_contacts(score, t):
    return {c["chain"]: c for c in score.get("contacts", [])
            if c["start"] <= t < c["end"] or (abs(t-score["duration"]) < 1e-10 and c["end"] == score["duration"])}


def get_track(score, name):
    if name in ("root", "rotation"):
        return score["tracks"][name]
    try:
        return score["tracks"]["targets"][name]
    except KeyError as e:
        raise ScoreError(f"Unknown track {name!r}; choose root, rotation or a chain name") from e


def set_key(score, track, time, value, curve="smooth"):
    result = copy.deepcopy(score)
    keys = get_track(result, track)
    key = {"time": time, "value": value, "curve": curve}
    keys[:] = sorted([k for k in keys if abs(k["time"]-time) > 1e-10] + [key], key=lambda k:k["time"])
    return validate(result)


def delete_key(score, track, time):
    result = copy.deepcopy(score)
    keys = get_track(result, track)
    found = any(abs(k["time"]-time) < 1e-10 for k in keys)
    if not found:
        raise ScoreError(f"No key at t={time:g} in track {track}")
    keys[:] = [k for k in keys if abs(k["time"]-time) > 1e-10]
    return validate(result)
