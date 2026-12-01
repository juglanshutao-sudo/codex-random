"""Build three layouts of the same deterministic meter readings."""
import argparse
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import random

import pyarrow as pa
import pyarrow.parquet as pq


def build(directory):
    directory.mkdir(parents=True, exist_ok=True)
    count = 256
    table = pa.table({
        "meter": pa.array(range(count), type=pa.int32()),
        "sector": ["north", "east", "south", "west"] * 64,
        "day": [date(2025, 1, 1) + timedelta(days=i // 4) for i in range(count)],
        "kwh": pa.array([Decimal(i).scaleb(-2) for i in range(count)], pa.decimal128(8, 2)),
        "reading": pa.array([None if i < 32 or i % 17 == 0 else
                             float("nan") if i % 23 == 0 else i / 10 for i in range(count)]),
    })
    order = list(range(count))
    random.Random(853).shuffle(order)
    for name, data, stats in [("sorted", table, True), ("shuffled", table.take(order), True),
                              ("no-statistics", table, False)]:
        pq.write_table(data, directory / f"{name}.parquet", row_group_size=32,
                       write_statistics=stats, compression="snappy")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    build(parser.parse_args().directory)
