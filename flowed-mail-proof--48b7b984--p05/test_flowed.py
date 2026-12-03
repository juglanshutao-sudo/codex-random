import base64
from pathlib import Path
import unittest
from flowed import physical, proof, parts, ProofError

ROOT = Path(__file__).resolve().parent


def mail(body, params="format=flowed; delsp=yes", encoding="8bit", charset="utf-8"):
    header = f"Content-Type: text/plain; charset={charset}; {params}\r\nContent-Transfer-Encoding: {encoding}\r\n\r\n"
    return header.encode() + (body.encode() if isinstance(body, str) else body)


def meaning(report):
    return [(u["kind"], u["depth"], u["text"]) for u in report["units"]]


class Core(unittest.TestCase):
    def check_roundtrip(self, message, expected, part=None):
        for width in (8, 24, 72):
            _, encoded, report = proof(message, part, width)
            self.assertEqual(meaning(report), expected)
            self.assertEqual(meaning(proof(encoded, None, width)[2]), expected)
        return report

    def test_reception(self):
        body = "> one  \r\n> two\r\n>>new\r\n> > literal\r\n  starts\r\n From home\r\n >arrow\r\n> -- \r\n"
        expected = [("paragraph",1,"one two"),("fixed",2,"new"),("fixed",1,"> literal"),
                    ("fixed",0," starts"),("fixed",0,"From home"),("fixed",0,">arrow"),("signature",1,"-- ")]
        self.check_roundtrip(mail(body), expected)

    def test_exception_boundaries(self):
        report = self.check_roundtrip(mail("a \r\n>b \r\n> -- \r\nend "), [
            ("paragraph",0,"a"),("paragraph",1,"b"),("signature",1,"-- "),("paragraph",0,"end")])
        self.assertEqual([(x["line"], x["code"]) for x in report["warnings"]], [
            (1,"quote-depth-change"),(2,"signature-after-soft"),(4,"end-after-soft")])

    def test_ascii_no_and_blank_terminator(self):
        b = "a  \r\nb\r\ntail \r\n\r\n  \r\n\r\n"
        for params in ["format=flowed", "format=FLOWED; DelSp=No", "format=flowed; delsp=unknown"]:
            self.check_roundtrip(mail(b, params), [("paragraph",0,"a  b"),("paragraph",0,"tail "),("paragraph",0," ")])

    def test_unicode_and_collision(self):
        self.check_roundtrip(mail("门廊处的花 \r\n架旁边\r\n- \r\n-\r\n--  \r\n\r\n"),
                             [("paragraph",0,"门廊处的花架旁边"),("paragraph",0,"--"),("paragraph",0,"-- ")])

    def test_fixed_layout(self):
        msg = mail("  table   \r\n>code\r\n-- \r\nlast", "format=nonsense; delsp=yes")
        self.check_roundtrip(msg, [("fixed",0,x) for x in ["  table   ",">code","-- ","last"]])
        self.assertEqual(proof(msg,None,8)[0], "  table   \n>code\n-- \nlast")

    def test_transport(self):
        self.check_roundtrip(mail(b"caf=E9=20\r\n=E8re\r\n",encoding="quoted-printable",charset="iso-8859-1"),
                             [("paragraph",0,"caféère")])
        self.check_roundtrip(mail(base64.b64encode("夜 \r\n市".encode()),encoding="base64"), [("paragraph",0,"夜市")])
        self.check_roundtrip(mail(" \r\n\r\n"), [("fixed",0,""),("fixed",0,"")])

    def test_selection(self):
        data = (ROOT / "examples/handover.eml").read_bytes()
        self.assertEqual(list(parts(data)), ["1", "2"])
        self.assertEqual(proof(data,None,72)[2]["part"], "1")
        self.assertEqual(proof(data,"2",72)[2]["format"], "fixed")
        with self.assertRaises(ProofError):
            proof(data.replace(b"attachment;", b"inline;"), None, 72)
        with self.assertRaises(ProofError):
            proof(data, "1.3", 72)

    def test_bad_encodings(self):
        for m in [mail("???", encoding="base64"),mail("=QQ",encoding="quoted-printable"),mail("ok",charset="fantasy"),
                  mail(b"\xff"),mail("body", encoding="deflate"), mail("A\x00B")]:
            with self.subTest(msg=m), self.assertRaises(ProofError):
                proof(m, None, 24)

    def test_newlines(self):
        self.assertEqual(physical(""), ([],False))
        self.assertEqual(physical("a\x85b\u2028c\r\n\n"), (["a\x85b\u2028c",""],True))

    def test_unbroken_overwidth(self):
        report = self.check_roundtrip(mail("abcdefghijklmno \r\nxyz\r\n"), [("paragraph",0,"abcdefghijklmnoxyz")])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(proof(mail("abcdefghijklmno \r\nxyz\r\n"),None,8)[2]["warnings"][0]["code"],
                         "unbreakable-over-width")


if __name__ == "__main__":
    unittest.main()
