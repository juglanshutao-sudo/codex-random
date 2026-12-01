"""Read hourly observations and retain an explicit mask for unobserved counts."""
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta
import gzip
from pathlib import Path
import numpy as np

HOUR = timedelta(hours=1)


def parse_hour(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is not None or t.minute or t.second or t.microsecond:
        raise ValueError("timestamps must be timezone-naive whole hours on one clock")
    return t


@dataclass
class Series:
    start: datetime
    values: np.ndarray


def read_series(path):
    path = Path(path)
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["timestamp", "count"]:
            raise ValueError("expected CSV columns timestamp,count in this order")
        values = []
        previous = None
        for row in reader:
            try:
                t = parse_hour(row["timestamp"])
                count = int(row["count"])
                if None in row or count < 0:
                    raise ValueError("expected a nonnegative integer count")
                if previous is None:
                    start = t
                else:
                    hours = (t - previous) // HOUR
                    if hours < 1:
                        raise ValueError("duplicate or out-of-order timestamp")
                    values.extend([np.nan] * (hours-1))
                values.append(float(count))
                previous = t
            except (TypeError, ValueError, OverflowError) as e:
                raise ValueError(f"CSV line {reader.line_num}: {e}") from None
    if not values:
        raise ValueError("empty input series")
    return Series(start, np.array(values))
