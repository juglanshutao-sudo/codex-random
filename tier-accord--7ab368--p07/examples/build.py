"""Build the original river field-notes fixture in the EAF 3.0 interchange format."""
from pathlib import Path
from xml.etree import ElementTree as X

HERE = Path(__file__).parent


def make(side):
    new = side != "base"
    root = X.Element("ANNOTATION_DOCUMENT", AUTHOR="Field workshop", DATE="2026-12-02T08:00:00+00:00", FORMAT="3.0", VERSION="3.0")
    root.set("{http://www.w3.org/2001/XMLSchema-instance}noNamespaceSchemaLocation", "http://www.mpi.nl/tools/elan/EAFv3.0.xsd")
    header = X.SubElement(root, "HEADER", MEDIA_FILE="", TIME_UNITS="milliseconds")
    X.SubElement(header, "MEDIA_DESCRIPTOR", MEDIA_URL="file:///archive/river.wav", RELATIVE_MEDIA_URL="./river.wav", MIME_TYPE="audio/x-wav")
    X.SubElement(header, "PROPERTY", NAME="lastUsedAnnotationId").text = "5" if new else "2"
    order = X.SubElement(root, "TIME_ORDER")
    times = [0, 950 if side == "B" else 1000]
    if new:
        times.extend([1000, 1700] if side == "A" else [2200, 2800])
    for i, ms in enumerate(times, 1):
        X.SubElement(order, "TIME_SLOT", TIME_SLOT_ID=f"ts{i}", TIME_VALUE=str(ms))
    def tier(name, how, parent=None):
        attrs = {"TIER_ID": name, "LINGUISTIC_TYPE_REF": how}
        if parent:
            attrs["PARENT_REF"] = parent
        return X.SubElement(root, "TIER", attrs)
    def ann(t, key, value, **attrs):
        wrap = X.SubElement(t, "ANNOTATION")
        typ = "REF_ANNOTATION" if "ANNOTATION_REF" in attrs else "ALIGNABLE_ANNOTATION"
        obj = X.SubElement(wrap, typ, ANNOTATION_ID=key, **attrs)
        X.SubElement(obj, "ANNOTATION_VALUE").text = value
    line = tier("utterance", "utterance")
    ann(line, "a1", {"base":"river", "A":"the river", "B":"River."}[side], TIME_SLOT_REF1="ts1", TIME_SLOT_REF2="ts2")
    if new:
        ann(line, "a3", "bend" if side == "A" else "shore", TIME_SLOT_REF1="ts3", TIME_SLOT_REF2="ts4")
    translation = tier("translation", "translation", "utterance")
    ann(translation, "a2", "河流" if side == "B" else "河", ANNOTATION_REF="a1")
    words = tier("words", "words", "utterance")
    if new:
        ann(words, "a4", "river" if side == "A" else "south", ANNOTATION_REF="a3")
        ann(words, "a5", "bend" if side == "A" else "shore", ANNOTATION_REF="a3", PREVIOUS_ANNOTATION="a4")
    tier("syllables", "syllables", "utterance")
    for kind, constraint in [("utterance",None), ("translation","Symbolic_Association"), ("words","Symbolic_Subdivision"), ("syllables","Included_In")]:
        d = {"LINGUISTIC_TYPE_ID":kind, "GRAPHIC_REFERENCES":"false", "TIME_ALIGNABLE":str(constraint in (None, "Included_In")).lower()}
        if constraint: d["CONSTRAINTS"] = constraint
        X.SubElement(root, "LINGUISTIC_TYPE", d)
    for c in ("Symbolic_Association","Symbolic_Subdivision","Included_In"):
        X.SubElement(root,"CONSTRAINT",STEREOTYPE=c,DESCRIPTION=c.replace("_"," "))
    X.indent(root)
    X.ElementTree(root).write(HERE / (side + ".eaf"), encoding="utf-8", xml_declaration=True)

if __name__ == "__main__":
    for label in ("base","A","B"): make(label)
