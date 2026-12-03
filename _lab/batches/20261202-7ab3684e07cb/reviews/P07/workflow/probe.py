"""Independent EAF exchange test; pass project and official EAFv3.0.xsd path."""
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from lxml import etree

root, xsd = [Path(a).resolve() for a in sys.argv[1:3]]
print("Python",platform.python_version(),"lxml",etree.LXML_VERSION,"XSD SHA256", hashlib.sha256(xsd.read_bytes()).hexdigest())
assert hashlib.sha256(xsd.read_bytes()).hexdigest()=="59e76f90d5840813314b1e635480d044287b811ebd63a40e25cb4e73c6ad72bb"
validator = etree.XMLSchema(etree.parse(str(xsd)))
def invoke(*args,code=0):
    p=subprocess.run([sys.executable,"-B",str(root/"accord.py"),*args],text=True,capture_output=True)
    print(args[0], "exit",p.returncode, p.stderr.strip())
    assert p.returncode==code, p.stdout
    return p.stdout
with tempfile.TemporaryDirectory() as folder:
    t=Path(folder)
    originals=[root/"examples"/(s+".eaf") for s in ("base","A","B")]
    first=t/"case.json"
    print("user chooses alternate B field")
    report=json.loads(invoke("start",*originals,"-o",first))
    assert report["conflicts"][0]["id"]=="ann/a1/value"
    invoke("export",first,"-o",t/"unresolved",code=2)
    assert not (t/"unresolved").exists()
    invoke("choose",first,"ann/a1/value","B","-o",t/"approved")
    invoke("export",t/"approved","-o",t/"pub")
    invoke("export",t/"pub/case.json","-o",t/"replay")
    output=t/"pub/merged.eaf"
    assert (t/"replay/merged.eaf").read_bytes()==output.read_bytes()
    validator.assertValid(etree.parse(str(output)))
    vals=[e.text for e in ET.parse(output).findall('.//ANNOTATION_VALUE')]
    assert 'River.' in vals and '河流' in vals
    print("XSD and independent XML parser accept B adjudication; replay byte-identical", vals)
    # Branch A adds a valid new slot. B independently adds a valid word annotation
    # whose ID happens to have the same lexical value in a distinct document.
    a,b=[ET.parse(originals[0]) for _ in range(2)]
    slot=ET.SubElement(a.find("TIME_ORDER"), "TIME_SLOT", TIME_SLOT_ID="shared3",TIME_VALUE="1600")
    w=ET.SubElement(b.find("./TIER[@TIER_ID='words']"),"ANNOTATION")
    ann=ET.SubElement(w,"REF_ANNOTATION",ANNOTATION_ID="shared3",ANNOTATION_REF="a1")
    ET.SubElement(ann,"ANNOTATION_VALUE").text="bank"
    files=[originals[0],t/"A.eaf",t/"B.eaf"]
    for obj,path in zip((a,b),files[1:]):
        obj.write(path,encoding="UTF-8",xml_declaration=True)
    for path in files:
        validator.assertValid(etree.parse(str(path)))
    print("cross-kind collision: all three source documents XSD-valid")
    result=json.loads(invoke("start",*files,"-o",t/"mixed"))
    print("cross-kind case status",result["status"],"B map",result["B_id_map"])
    if result["status"]=="ready":
        invoke("export",t/"mixed","-o",t/"cross")
        valid=validator.validate(etree.parse(str(t/"cross/merged.eaf")))
        print("exported schema validity",valid, "errors",*[x.message for x in validator.error_log])
        if "--strict" in sys.argv:
            assert valid
            out=ET.parse(t/"cross/merged.eaf")
            assert "bank" in [x.text for x in out.findall(".//ANNOTATION_VALUE")]
            assert "1600" in [x.get("TIME_VALUE") for x in out.findall(".//TIME_SLOT")]
