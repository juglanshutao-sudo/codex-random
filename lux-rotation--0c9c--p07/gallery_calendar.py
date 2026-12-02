"""Expand weekly gallery hours into UTC intervals, with dated replacements."""
import re
from datetime import date, datetime, time, timedelta, timezone

DAYS = ("mon","tue","wed","thu","fri","sat","sun")
MINUTE = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d(?:[+-](?:[01]\d|2[0-3]):[0-5]\d)?\Z")


def shifts(items):
    if not isinstance(items,list):
        raise ValueError("calendar shifts must be a list of [start,end] pairs")
    result = []
    for pair in items:
        if not isinstance(pair,list) or len(pair)!=2 or not all(isinstance(t,str) for t in pair):
            raise ValueError("calendar shift requires [start,end] local times")
        start, end = pair
        if not MINUTE.fullmatch(start) or not (end=="24:00" or MINUTE.fullmatch(end)):
            raise ValueError("calendar times require HH:MM, optionally with UTC offset; 24:00 may end a shift")
        result.append((start,end))
    return result


def resolve(day, clock, zone):
    if clock=="24:00":
        day += timedelta(days=1)
        clock = "00:00"
    wall = datetime.combine(day,time.fromisoformat(clock))
    naive = wall.replace(tzinfo=None)
    actual = set()
    for fold in (0,1):
        local = naive.replace(tzinfo=zone,fold=fold)
        utc = local.astimezone(timezone.utc)
        if utc.astimezone(zone).replace(tzinfo=None) == naive:
            if wall.tzinfo is None or wall.utcoffset()==local.utcoffset():
                actual.add(utc)
    if len(actual)!=1:
        raise ValueError(f"calendar boundary {day} {clock} is ambiguous, nonexistent or has the wrong offset in {zone}; set a dated override")
    return actual.pop()


class WeeklyHours:
    def __init__(self, data, zone):
        if not isinstance(data,dict) or set(data)-{"weekly","overrides"} or "weekly" not in data:
            raise ValueError("calendar requires weekly and optionally overrides")
        self.zone = zone
        weekly = data["weekly"]
        if not isinstance(weekly,dict) or set(weekly)-set(DAYS):
            raise ValueError("weekly keys must be mon..sun")
        self.week = {key:shifts(value) for key,value in weekly.items()}
        self.overrides = {date.fromisoformat(key):shifts(value) for key,value in data.get("overrides",{}).items()}
        self.cache = {}

    def edges(self, start, end):
        day = start.astimezone(self.zone).date()
        last_day = (end-timedelta(microseconds=1)).astimezone(self.zone).date()
        result = []
        while day <= last_day:
            if day not in self.cache:
                items = self.overrides.get(day,self.week.get(DAYS[day.weekday()],[]))
                periods = sorted((resolve(day,a,self.zone), resolve(day,b,self.zone)) for a,b in items)
                if any(a>=b for a,b in periods):
                    raise ValueError(f"calendar {day}: end must follow start; split overnight shifts at 24:00")
                if any(b>c for (_,b),(c,_) in zip(periods,periods[1:])):
                    raise ValueError(f"calendar {day}: overlapping opening shifts")
                self.cache[day] = [edge for pair in periods for edge in pair]
            result.extend(self.cache[day])
            if day==last_day:
                break
            day += timedelta(days=1)
        return result
