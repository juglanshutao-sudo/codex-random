"""V0: two files, explicitly linked revisit, original record bytes readable offline."""
import argparse
import hashlib
from pathlib import Path
from io import BytesIO
from warcio.archiveiterator import ArchiveIterator
from warcio.warcwriter import WARCWriter
from make_fixtures import IDS

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sources", nargs="+", type=Path)
    args = parser.parse_args()
    found = {}
    for path in args.sources:
        with path.open("rb") as stream:
            for record in ArchiveIterator(stream):
                rid = record.rec_headers.get_header("WARC-Record-ID")
                block = record.raw_stream.read()
                record.raw_stream = BytesIO(block)
                found[rid] = record
    revisit = found[IDS[1]]
    origin = revisit.rec_headers.get_header("WARC-Refers-To")
    if origin not in found:
        print("unresolved", origin)
        return 2
    exported = BytesIO()
    writer = WARCWriter(exported, gzip=True)
    for key in [origin, IDS[1]]:
        found[key].raw_stream.seek(0)
        writer.write_record(found[key])
    portable = {}
    for rec in ArchiveIterator(BytesIO(exported.getvalue())):
        portable[rec.rec_headers.get_header("WARC-Record-ID")] = (
            rec.rec_headers.get_header("WARC-Refers-To"), rec.raw_stream.read())
    body = portable[portable[IDS[1]][0]][1]
    assert len(portable) == 2 and body == b"Rain log, station 17\n14.2 mm\n"
    print("input records", len(found), "exported", len(portable), "offline payload SHA256", hashlib.sha256(body).hexdigest())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
