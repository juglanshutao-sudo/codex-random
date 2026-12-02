"""Differential test with the public Astropy VOTable reader and writer."""
import io
from pathlib import Path
import sys

import astropy
from astropy.io.votable import parse, writeto
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nullspine import extract


def normalize(value, datatype):
    if value is np.ma.masked:
        return None
    if isinstance(value, (list, np.ndarray)):
        return [normalize(x, datatype) for x in value]
    if datatype == "bit":
        return int(value)
    return value.item() if hasattr(value, "item") else value


def check(path):
    document = parse(path)
    for table in document.iter_tables():
        reference = [{f.ID: normalize(row[f.ID], f.datatype) for f in table.fields}
                     for row in table.array]
        result = list(extract(path, table.ID, None, False))
        assert result == reference, (table.ID, result, reference)
        print(f"Astropy {astropy.__version__} reads {table.ID}: {len(result)} rows × {len(table.fields)} fields agree")
    # Second direction, an independently serialized BINARY2 payload.
    stream = io.BytesIO()
    writeto(document, stream, tabledata_format="binary2")
    data = stream.getvalue()
    for table in document.iter_tables():
        rewritten = list(extract(io.BytesIO(data), table.ID, None, False))
        assert rewritten == list(extract(path, table.ID, None, False))
        print(f"Astropy writer re-encodes {table.ID}: identical projected records")


if __name__ == "__main__":
    check(ROOT / "examples/ivoa-figure4.vot")
    check(ROOT / "examples/survey.vot")
