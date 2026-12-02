"""Build detection histories from deployed seconds and individual observation rows."""
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass, field

from station_io import DAY, HOUR, instant, iso


@dataclass
class Cell:
    site: str
    number: int
    start: int
    end: int
    active: list = field(default_factory=list)
    segments: list = field(default_factory=list)
    records: list = field(default_factory=list)
    union: int = 0
    devices: int = 0
    value: str = "NA"
    reason: str = "no_effort"


def merged(intervals):
    result = []
    for a, b in sorted(intervals):
        if result and a <= result[-1][1]:
            result[-1] = (result[-1][0], max(b, result[-1][1]))
        else:
            result.append((a, b))
    return result


def deployment_segments(dep, outages, disabled):
    """Partition one deployment where the set of active outages changes."""
    changes = defaultdict(list)
    changes[dep.start]
    changes[dep.end]
    for o in outages:
        changes[o.start].append((True, o))
        changes[o.end].append((False, o))
    active = {}
    ends = sorted(changes)
    for a, b in zip(ends, ends[1:]):
        for entering, o in changes[a]:
            if entering:
                active[o.line] = o
            else:
                del active[o.line]
        causes = sorted(active.values(), key=lambda o: o.line)
        state = disabled or ("outage" if causes else "active")
        yield a, b, state, causes


def analyze(config, deployments, outages, observations):
    start = instant(config["survey_start"], "survey_start")
    width = config["occasion_hours"] * HOUR
    n = config["occasions"]
    end = start + width * n
    sites = sorted({dep.station for dep in deployments.values()})
    cells = {(site, i): Cell(site, i+1, start+i*width, start+(i+1)*width)
             for site in sites for i in range(n)}
    levels = defaultdict(set)
    for obs in observations:
        levels[obs.dep].add(obs.level)
    active_intervals, active_starts = {}, {}
    for dep in deployments.values():
        disabled = ""
        if dep.clock_issue:
            disabled = "timestamp_issue"
        elif levels[dep.id] and config["level"] not in levels[dep.id]:
            disabled = "level_unavailable"
        runs = []
        for a, b, state, causes in deployment_segments(dep, outages[dep.id], disabled):
            if state == "active":
                runs.append((a, b))
            lo, hi = max(start, a), min(end, b)
            if lo >= hi:
                continue
            for i in range((lo-start)//width, (hi-1-start)//width+1):
                cell = cells[dep.station, i]
                left, right = max(cell.start, lo), min(cell.end, hi)
                if state == "active":
                    cell.active.append((left, right))
                cell.segments.append(dict(deploymentID=dep.id, cameraID=dep.camera,
                        deployment_row=dep.line, start_utc=iso(left), end_utc=iso(right),
                        state=state, outage_rows=[o.line for o in causes],
                        outage_reasons=[o.reason for o in causes]))
        active_intervals[dep.id] = runs
        active_starts[dep.id] = [a for a, b in runs]
    ledger = []
    for obs in observations:
        dep = deployments.get(obs.dep)
        i = (obs.start - start) // width
        in_survey = 0 <= i < n
        cell = cells.get((dep.station, i)) if dep and in_survey else None
        if not dep:
            status = "unknown_deployment"
        elif obs.level != config["level"]:
            status = "other_level"
        elif not in_survey:
            status = "outside_survey"
        elif dep.clock_issue:
            status = "timestamp_issue"
        elif not dep.start <= obs.start <= obs.end < dep.end:
            status = "outside_deployment"
        else:
            pos = bisect_right(active_starts[dep.id], obs.start) - 1
            if pos < 0 or active_intervals[dep.id][pos][1] <= obs.end:
                status = "during_outage"
            elif obs.kind != "animal" or obs.species != config["species"]:
                status = "other_taxon_or_type"
            else:
                status = "detected"
        record = dict(locationID=dep.station if dep else "", occasion=i+1 if in_survey else "",
                      observationID=obs.id, observations_row=obs.line, deploymentID=obs.dep,
                      eventID=obs.event, eventStart=iso(obs.start), eventEnd=iso(obs.end),
                      observationLevel=obs.level, observationType=obs.kind,
                      scientificName=obs.species, disposition=status)
        ledger.append(record)
        if cell:
            cell.records.append(record)
    for cell in cells.values():
        cell.devices = sum(b-a for a, b in cell.active)
        cell.union = sum(b-a for a, b in merged(cell.active))
        if not cell.union:
            continue
        if config["partial"] == "full" and cell.union < width:
            cell.reason = "partial_excluded"
        elif any(r["disposition"] == "detected" for r in cell.records):
            cell.value, cell.reason = "1", "detected"
        else:
            cell.value, cell.reason = "0", "surveyed_no_detection"
    return cells, ledger


def duration_days(ticks):
    return round(ticks / DAY, 10)


def cell_dict(cell):
    return dict(locationID=cell.site, occasion=cell.number, start_utc=iso(cell.start),
                end_utc=iso(cell.end), detection=cell.value, reason=cell.reason,
                station_days=duration_days(cell.union), device_days=duration_days(cell.devices),
                station_microseconds=cell.union, device_microseconds=cell.devices,
                segments=cell.segments, observations=cell.records)
