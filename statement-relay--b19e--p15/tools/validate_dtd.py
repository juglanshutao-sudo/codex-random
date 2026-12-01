"""Optional external structure check: python3 tools/validate_dtd.py /path/to/ofx201.dtd"""
from hashlib import sha256
from pathlib import Path
import sys
from lxml import etree

root = Path(__file__).resolve().parents[1]
dtd_path = Path(sys.argv[1])
print("OFX 2.0.1 DTD SHA-256", sha256(dtd_path.read_bytes()).hexdigest())
dtd = etree.DTD(str(dtd_path))
for source in sorted((root / "examples").glob("*.ofx")):
    dtd.assertValid(etree.parse(str(source)))
    print(source.name, "validated")
