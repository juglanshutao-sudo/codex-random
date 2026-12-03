import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from quorum import plan, read_report

HERE = Path(__file__).parent.resolve()
EX = HERE/"examples"
MANIFEST = json.loads((EX/"busy-veil.json").read_text())
ORIGINAL = (EX/"busy-veil.ics").read_bytes()
DIGEST = "5ae37863bd103df551b107650fc68d28a4c4f3ff3af30e689fb79985c0147255"


def calculate(files):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        m = copy.deepcopy(MANIFEST)
        m["people"] = {}
        for n,(person,raw,settings) in enumerate(files):
            name = str(n)+".ics"
            (folder/name).write_bytes(raw)
            m["people"].setdefault(person,[]).append({"file":name,"complete":True,**settings})
        (folder/"m.json").write_text(json.dumps(m))
        return plan(folder/"m.json")


def bound(person="A", subject="mailto:room@example.test", raw=ORIGINAL):
    return {"binding":dict(profile="busy-veil",person=person,subject=subject,reference="Handoff17",
                           sha256=hashlib.sha256(raw).hexdigest())}


class Handoff(unittest.TestCase):
    def test_original_source_and_digest(self):
        self.assertEqual((len(ORIGINAL),hashlib.sha256(ORIGINAL).hexdigest()),(282,DIGEST))
        report=plan(EX/"busy-veil.json")
        self.assertEqual(report,read_report(HERE/"evidence/busy-veil-report.json"))
        self.assertEqual(report["sources"][0]["binding"]["sha256"],DIGEST)
        self.assertEqual(report["sources"][0]["method"],"LOCAL-PUBLISH")
        self.assertNotIn("room@example",json.dumps(report))
        for result in report["policies"].values():
            self.assertEqual(result["blocked_seconds"],9000)
            self.assertEqual(result["windows"][0]["start_range_inclusive"],
                             ["2026-11-02T16:30:00Z","2026-11-02T17:00:00Z"])

    def test_evidence_and_roles(self):
        mutations = [
            (ORIGINAL,{}), (ORIGINAL,{"complete":False,**bound()}),
            (ORIGINAL,bound("B")), (ORIGINAL,bound(raw=b"other")),
        ]
        for before,after in [(b"BEGIN:VFREEBUSY",b"METHOD:REQUEST\r\nBEGIN:VFREEBUSY"),
                              (b"BEGIN:VFREEBUSY",b"METHOD:PUBLISH\r\nBEGIN:VFREEBUSY"),
                              (b"UID:",b"REQUEST-STATUS:3.7;Failed\r\nUID:"),
                              (b"UID:",b"ATTENDEE:mailto:a@example.org\r\nUID:"),
                              (b"UID:",b"ORGANIZER:mailto:a@example.org\r\nUID:"),
                              (b"DTEND:20261102T180000Z\r\n",b""),
                              (b"Busy Veil",b"Other Client")]:
            raw=ORIGINAL.replace(before,after)
            mutations.append((raw,bound(raw=raw)))
        for raw, settings in mutations:
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                calculate([("A",raw,settings)])

    def test_canonical_mailbox_and_conflicting_assignment(self):
        def explicit(address):
            return ORIGINAL.replace(b"BEGIN:VFREEBUSY", b"METHOD:PUBLISH\r\nBEGIN:VFREEBUSY").replace(
                b"UID:", b"ORGANIZER:"+address+b"\r\nUID:")
        original = explicit(b"mailto:room@example.test")
        equiv = explicit(b"MAILTO:room@EXAMPLE.TEST")
        distinct = explicit(b"mailto:Room@example.test")
        for second in (original,equiv):
            with self.assertRaisesRegex(ValueError,"另一个代号"):
                calculate([("A",original,{}),("B",second,{})])
        self.assertEqual(len(calculate([("A",original,{}),("A",equiv,{})])["sources"]),2)
        self.assertEqual(len(calculate([("A",original,{}),("B",distinct,{})])["people"]),2)
        self.assertEqual(len(calculate([("A",ORIGINAL,bound()),("A",equiv,{})])["sources"]),2)
        with self.assertRaisesRegex(ValueError,"同一原件"):
            calculate([("A",ORIGINAL,bound()),("B",ORIGINAL,bound("B","urn:example:B"))])
        different = ORIGINAL.replace(b"20261201T181710Z",b"20261201T181711Z")
        with self.assertRaisesRegex(ValueError,"同一来源凭据"):
            calculate([("A",ORIGINAL,bound()),("B",different,bound("B","urn:example:B",different))])


if __name__=="__main__":
    unittest.main()
