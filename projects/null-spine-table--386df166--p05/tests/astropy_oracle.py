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


def check_archive_examples():
    data = Path(astropy.__file__).parent / "io/votable/tests/data"
    obscore = data / "binary2_variable_length_char.xml"
    rec = next(extract(obscore, None, None, False))
    value = parse(obscore).get_first_table().array[0]["access_format"]
    assert rec["access_format"] == value == "application/x-votable+xml;content=datalink"
    print("Upstream ObsCore example: bounded access_format agrees")

    gaia = data / "binary2_masked_strings.xml"
    ref = parse(gaia).get_first_table().array
    records = list(extract(gaia, None, None, False))
    assert len(records) == len(ref) == 3
    for result, row in zip(records, ref):
        for key in ("source_id", "ra", "dec", "a_g_val", "datalink_url"):
            assert result[key] == normalize(row[key], None)
        # Gaia flags the entire final character cell. Astropy 7.2.0 maps it to "".
        assert result["epoch_photometry_url"] is None and row["epoch_photometry_url"] == ""
    print("Upstream Gaia DR2: 3 rows × 5 fields agree; flagged epoch_photometry_url is null in Null Spine, empty string in Astropy 7.2.0")


if __name__ == "__main__":
    check(ROOT / "examples/ivoa-figure4.vot")
    check(ROOT / "examples/survey.vot")
    check_archive_examples()
