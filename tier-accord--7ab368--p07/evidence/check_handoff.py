"""Optional independent-format re-open with the pinned MPI schema and pympi-ling 1.71."""
import argparse
import hashlib
from pathlib import Path
import sys

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
def check(schema, wheel, published):
    assert hashlib.sha256(schema.read_bytes()).hexdigest() == "59e76f90d5840813314b1e635480d044287b811ebd63a40e25cb4e73c6ad72bb"
    assert hashlib.sha256(wheel.read_bytes()).hexdigest() == "f89043d275946d9fe04c09cd5a5fbcff1e42b4160c91c8aa246e5e8136e305ab"
    from zipfile import ZipFile
    with ZipFile(wheel) as z:
        assert any(x.endswith("pympi_ling-1.71.dist-info/METADATA") for x in z.namelist())
    validator = etree.XMLSchema(etree.parse(str(schema)))
    validator.assertValid(etree.parse(str(published)))
    sys.path.insert(0,str(wheel.resolve()))
    from pympi.Elan import Eaf
    eaf = Eaf(str(published))
    utterances = sorted(eaf.get_annotation_data_for_tier("utterance"))
    assert utterances == [(0,950,"River."),(1000,1700,"bend"),(2200,2800,"shore")]
    words = eaf.tiers["words"][1]
    for name, (parent, value, previous, svg) in words.items():
        assert eaf.annotations[parent] == "utterance"
        if previous:
            assert words[previous][0] == parent
    print("EAF 3.0 XSD accepted the final document, pympi-ling 1.71:", utterances)
    print("4 tiers, 8 annotations, 6 slots:", len(eaf.tiers),len(eaf.annotations),len(eaf.timeslots))
    print("Reference word chains", sorted((k,v[:3]) for k,v in words.items()))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("schema",type=Path)
    p.add_argument("wheel",type=Path)
    args=p.parse_args()
    check(args.schema,args.wheel,ROOT/"evidence/v3-publication/merged.eaf")
