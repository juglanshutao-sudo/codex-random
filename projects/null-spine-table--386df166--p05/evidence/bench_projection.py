"""Report Python allocations during projection, excluding fixture generation."""
import argparse
import base64
import gc
from pathlib import Path
import platform
import struct
import sys
import tempfile
import tracemalloc

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--reader-dir", type=Path, default=Path(__file__).resolve().parents[1])
args = parser.parse_args()
sys.path.insert(0,str(args.reader_dir.resolve()))
from nullspine import extract

print("Python", platform.python_version(), platform.machine())
print("unselected_bytes\tpeak_python_bytes\tprojected_snr")
for size in (1024 * 1024, 12 * 1024 * 1024):
    with tempfile.TemporaryFile() as xml:
        xml.write(b'<VOTABLE version="1.5"><RESOURCE><TABLE><FIELD name="id" datatype="short"/>'
                  b'<FIELD name="pixels" datatype="unsignedByte" arraysize="*"/>'
                  b'<FIELD name="snr" datatype="double"/><DATA><BINARY2><STREAM encoding="base64">')
        wire = struct.pack(">Bhi", 0, 13, size) + bytes(size) + struct.pack(">d", 6.25)
        xml.write(base64.b64encode(wire))
        del wire
        xml.write(b'</STREAM></BINARY2></DATA></TABLE></RESOURCE></VOTABLE>')
        xml.seek(0)
        gc.collect()
        tracemalloc.start()
        result = list(extract(xml, None, ["snr"], False))
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert result == [{"snr": 6.25}]
        print(f"{size}\t{peak}\t{result[0]['snr']}")
