import io
from pathlib import Path
import struct
import unittest
from xml.etree import ElementTree as ET

from binary2 import Field, FormatError, rows
from nullspine import extract, projection

ROOT = Path(__file__).resolve().parents[1]


def cell(kind, size, raw, **kwargs):
    elem = ET.Element("FIELD", {"name": "x", "datatype": kind})
    if size:
        elem.set("arraysize", size)
    if "magic" in kwargs:
        ET.SubElement(elem, "VALUES", null=kwargs["magic"])
    data = b"\x00" + raw
    return next(rows(io.BytesIO(data), len(data), [Field.parse(elem)], [(0, "x")]))["x"]


class Reader(unittest.TestCase):
    def test_figure4(self):
        first, second = list(extract(ROOT/"examples/ivoa-figure4.vot", None, [], False))
        self.assertEqual([first["aString"], first["aShort"], first["varInts"]], ["Apple",None,[1,2,4,8,16]])
        self.assertEqual([second["aString"], second["aShort"], second["varInts"]], ["Orange",15,[23,-11,9]])
        self.assertEqual([round(x,2) for x in second["Floats"]], [2.33,4.66,9.53])
        self.assertEqual([round(x,2) for x in first["Floats"]], [1.62,4.56,3.44])

    def test_cross_byte_null_and_variable(self):
        out = list(extract(ROOT/"examples/survey.vot", "#2", ["snr","flux"], False))
        self.assertEqual(out, [{"snr":None,"flux":None},{"snr":6.25,"flux":[]},
                               {"snr":3.5,"flux":[1.5,-0.5,4.0]}])
        self.assertEqual(list(out[0]),["snr","flux"])

    def test_duplicate_field_names_and_ordinal_collision(self):
        fields = [ET.Element("FIELD", name=name) for name in ("count","count","#1","valid")]
        self.assertEqual(projection(fields, None), [(0,"#1"),(1,"#2"),(2,"#3"),(3,"valid")])
        with self.assertRaisesRegex(FormatError, "absent or ambiguous"):
            projection(fields, ["count"])
        self.assertEqual(projection(fields, ["#3","#2"]), [(2,"#3"),(1,"#2")])

    def test_truncation(self):
        with self.assertRaisesRegex(FormatError, r"row 1, column 1 .*payload at byte 5: need 8, have 4"):
            cell("int","*",struct.pack(">ii",2,9))
        with self.assertRaisesRegex(FormatError, "count at byte 1: need 4, have 2"):
            cell("short","*",b"\x00\x00")

    def test_numeric_array_shape_and_element_null(self):
        self.assertEqual(cell("short","2x3*",struct.pack(">i4h",4,1,-99,3,4),magic="-99"),
                         [[1,None],[3,4]])
        with self.assertRaisesRegex(FormatError,"violates arraysize"):
            cell("short","2x3*",struct.pack(">i",3))
        self.assertEqual(cell("doubleComplex","",struct.pack(">dd",float("nan"),2.5)),["NaN",2.5])

    def test_chars_bits_and_boolean(self):
        self.assertEqual(cell("char","3x2",b"A\x00\xffB C"),["A","B C"])
        self.assertEqual(cell("unicodeChar","2","星表".encode("utf-16be")),"星表")
        self.assertEqual(cell("boolean","3",b"T?0"),[True,None,False])
        self.assertEqual(cell("bit","9",b"\x81\x80"),[1,0,0,0,0,0,0,1,1])


if __name__ == "__main__":
    unittest.main()
