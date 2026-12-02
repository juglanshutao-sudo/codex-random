"""Optional independent check: python evidence/verify_external.py path/to/ResultList1.xml path/to/IOF.xsd"""
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from splits import load, review

def verify(example, schema_file):
    from lxml import etree
    etree.XMLSchema(etree.parse(str(schema_file))).assertValid(etree.parse(str(PROJECT/"examples/pine-hollow.xml")))
    print("Pine Hollow validated against IOF.xsd.")
    _, groups, _ = load(example.read_bytes())
    assert [k[3] for k, _ in groups] == ["1", "2", "3"]
    for group, course, expected in [(groups[0], None, ["501", "219", "98", "318", "457", "408"]),
                                    (groups[1], ["31","33","31","32","31"], ["693","888","339",None,None,None])]:
        out = review(group, course)
        actual = [leg["entries"][0]["seconds"] for leg in out["legs"]]
        assert actual == expected, (actual, expected)
        print(f"{out['course']}: {actual}")
    print("Both independently hand-calculated IOF example vectors matched.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
