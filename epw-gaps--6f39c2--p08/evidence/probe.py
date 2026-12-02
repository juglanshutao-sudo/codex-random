"""Bounded V0 replay. Four ordered EPW observations spanning two source years."""
import json
from datetime import datetime, timedelta

# (source year, month, day, EPW hour, dry bulb, global horizontal radiation)
ROWS = [(2002, 1, 31, 23, 99.9, 0), (2002, 1, 31, 24, 99.9, 0),
        (1991, 2, 1, 1, 99.9, 0), (1991, 2, 1, 3, 4.0, 9999)]


def intervals(use_source_year):
    starts = [datetime(y if use_source_year else 2001, m, d) + timedelta(hours=h - 1)
              for y, m, d, h, *_ in ROWS]
    return [int((b - a).total_seconds() / 3600) for a, b in zip(starts, starts[1:])]


if __name__ == "__main__":
    result = dict(calendar_gaps_hours=intervals(True), epw_gaps_hours=intervals(False),
                  dry_bulb_missing=sum(t >= 99.9 for *_, t, r in ROWS),
                  radiation_missing=sum(r >= 9999 for *_, t, r in ROWS),
                  valid_dark_hours=sum(r == 0 for *_, r in ROWS))
    assert result["epw_gaps_hours"] == [1, 1, 2]
    assert result["calendar_gaps_hours"][1] < 0
    assert list(result.values())[-3:] == [3, 1, 3]
    print(json.dumps(result, indent=2))
