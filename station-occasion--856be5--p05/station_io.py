"""Read the supported Camtrap DP projection and survey settings."""
import csv
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
TICK = timedelta(microseconds=1)
HOUR = 3_600_000_000
DAY = 24 * HOUR
ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])\Z")


class InputError(ValueError):
    pass


def instant(value, label):
    if not isinstance(value, str) or not ISO.fullmatch(value):
        raise InputError(f"{label}: require YYYY-MM-DDTHH:MM:SS with UTC offset")
    try:
        return (datetime.fromisoformat(value.replace("Z", "+00:00")) - EPOCH) // TICK
    except (ValueError, OverflowError) as exc:
        raise InputError(f"{label}: {exc}") from exc


def iso(ticks):
    return (EPOCH + ticks * TICK).isoformat().replace("+00:00", "Z")


def load_settings(path):
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    required = set("species occasion_hours occasions partial level".split())
    if not isinstance(config, dict) or set(config) - required not in ({"survey_start"}, {"station_starts"}) or not required <= set(config):
        raise InputError(f"{path.name}: expected {', '.join(sorted(required))} and either survey_start or station_starts")
    for key in ("occasion_hours", "occasions"):
        if type(config[key]) != int or config[key] < 1:
            raise InputError(f"{path.name}: {key} must be a positive integer")
    if config["partial"] not in ("any", "full") or config["level"] not in ("event", "media"):
        raise InputError(f"{path.name}: partial must be any/full and level event/media")
    if not isinstance(config["species"], str) or not config["species"].strip():
        raise InputError(f"{path.name}: empty species")
    anchors = config.get("station_starts", {"survey_start": config.get("survey_start")})
    if not isinstance(anchors, dict) or not anchors or not all(anchors):
        raise InputError(f"{path.name}: station_starts must map location IDs to timestamps")
    for key, value in anchors.items():
        start = instant(value, f"{path.name} anchor {key}")
        try:
            iso(start + HOUR * config["occasion_hours"] * config["occasions"])
        except OverflowError as exc:
            raise InputError(f"{path.name}: survey ends outside supported calendar at {key}") from exc
    return config


def rows(path, keys):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        fields = reader.fieldnames or []
        missing = set(keys.split()) - set(fields)
        if missing or len(fields) != len(set(fields)):
            raise InputError(f"{path.name}:1: missing {sorted(missing)} or repeated headers")
        try:
            for row in reader:
                if None in row or None in row.values():
                    raise InputError(f"{path.name}:{reader.line_num}: wrong field count")
                yield reader.line_num, {k: v.strip() for k, v in row.items()}
        except csv.Error as exc:
            raise InputError(f"{path.name}:{reader.line_num}: {exc}") from exc


@dataclass(frozen=True)
class Deployment:
    id: str
    station: str
    start: int
    end: int
    camera: str
    clock_issue: bool
    line: int


@dataclass(frozen=True)
class Observation:
    id: str
    dep: str
    event: str
    start: int
    end: int
    kind: str
    level: str
    species: str
    line: int


@dataclass(frozen=True)
class Outage:
    start: int
    end: int
    reason: str
    line: int


def require_id(value, seen, label):
    if not value or value in seen:
        raise InputError(f"{label}: empty or repeated ID {value!r}")


def load_data(folder):
    deps = {}
    cameras = defaultdict(list)
    for line, r in rows(folder / "deployments.csv", "deploymentID locationID deploymentStart deploymentEnd"):
        where = f"deployments.csv:{line}"
        ident = r["deploymentID"]
        require_id(ident, deps, where)
        a, b = [instant(r[key], where + " " + key) for key in ("deploymentStart", "deploymentEnd")]
        flag = r.get("timestampIssues", "").lower()
        if not r["locationID"] or b <= a or flag not in ("", "true", "false"):
            raise InputError(f"{where}: invalid location, deployment interval or timestampIssues")
        dep = Deployment(ident, r["locationID"], a, b, r.get("cameraID", ""), flag == "true", line)
        deps[ident] = dep
        if dep.camera:
            cameras[dep.camera].append(dep)
    if not deps:
        raise InputError("deployments.csv: no deployments")
    for camera, deployments in cameras.items():
        ordered = sorted(deployments, key=lambda d: d.start)
        for a, b in zip(ordered, ordered[1:]):
            if b.start < a.end:
                raise InputError(f"deployments.csv:{b.line}: camera {camera} already deployed on row {a.line}")
    outages = defaultdict(list)
    outage_path = folder / "outages.csv"
    if outage_path.exists():
        for line, r in rows(outage_path, "deploymentID start end reason"):
            where = f"outages.csv:{line}"
            dep = deps.get(r["deploymentID"])
            a, b = instant(r["start"], where), instant(r["end"], where)
            if not dep or not dep.start <= a < b <= dep.end or not r["reason"]:
                raise InputError(f"{where}: unknown deployment, outage outside deployment or empty reason")
            outages[dep.id].append(Outage(a, b, r["reason"], line))
    obs = []
    seen = set()
    for line, r in rows(folder / "observations.csv", "observationID deploymentID eventStart eventEnd observationType observationLevel scientificName"):
        where = f"observations.csv:{line}"
        ident = r["observationID"]
        require_id(ident, seen, where)
        seen.add(ident)
        a, b = instant(r["eventStart"], where), instant(r["eventEnd"], where)
        if b < a or r["observationLevel"] not in ("event", "media") or not r["deploymentID"]:
            raise InputError(f"{where}: invalid event interval, classification level or deploymentID")
        if r["observationType"] not in ("animal", "human", "vehicle", "blank", "unknown", "unclassified"):
            raise InputError(f"{where}: unrecognized observationType {r['observationType']!r}")
        obs.append(Observation(ident, r["deploymentID"], r.get("eventID", ""), a, b,
                               r["observationType"], r["observationLevel"], r["scientificName"], line))
    return deps, outages, obs
