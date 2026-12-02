"""Optional online verification. Fetch pinned pympi wheel + MPI schema; retain no downloads."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from urllib.request import urlopen

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
def fetch(url):
    with urlopen(url,timeout=20) as response:
        return response.read()

schema_bytes = fetch("https://www.mpi.nl/tools/elan/EAFv3.0.xsd")
checksum = hashlib.sha256(schema_bytes).hexdigest()
assert checksum == "59e76f90d5840813314b1e635480d044287b811ebd63a40e25cb4e73c6ad72bb"
schema = etree.XMLSchema(etree.fromstring(schema_bytes))
release = json.loads(fetch("https://pypi.org/pypi/pympi-ling/1.71/json"))
wheel = next(f for f in release["urls"] if f["packagetype"]=="bdist_wheel")
with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
    raw = fetch(wheel["url"])
    assert hashlib.sha256(raw).hexdigest() == wheel["digests"]["sha256"]
    package = Path(tmp)/wheel["filename"]
    package.write_bytes(raw)
    sys.path.insert(0,str(package))
    from pympi.Elan import Eaf
    print("MPI EAFv3.0.xsd SHA256", checksum)
    print("pympi-ling",release["info"]["version"],"wheel SHA256",wheel["digests"]["sha256"])
    for path in [*sorted((ROOT/"examples").glob("*.eaf")), ROOT/"evidence/publication/merged.eaf"]:
        schema.assertValid(etree.parse(str(path)))
        eaf = Eaf(str(path))
        print(path.relative_to(ROOT),"XSD PASS","tiers",len(eaf.tiers),"annotations",len(eaf.annotations),"slots",len(eaf.timeslots))
    assert set(eaf.get_annotation_data_for_tier("utterance"))=={(0,950,"the river"),(1000,1700,"bend"),(2200,2800,"shore")}
    for aid,(parent,text,previous,svg) in eaf.tiers["words"][1].items():
        assert eaf.annotations[parent] == "utterance"
        if previous: assert eaf.tiers["words"][1][previous][0] == parent
    print("pympi utterance intervals, values, parent references and predecessor references PASS")
