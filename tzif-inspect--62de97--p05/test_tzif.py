from datetime import datetime, timezone
from pathlib import Path
import struct
import unittest
from zoneinfo import ZoneInfo

from tzif import Invalid, describe, load, parse

FIXTURE = Path(__file__).parent / "examples/Example/Harbour"


def tiny(stamps=(0,), labels=(1,), version=b"\0", width=4):
    times = b"".join(s.to_bytes(width, "big", signed=True) for s in stamps)
    header = b"TZif" + version + bytes(15) + struct.pack(">6I",0,0,0,len(stamps),2,4)
    types = struct.pack(">iBBiBB",0,0,0,1800,1,2)
    return header + times + bytes(labels) + types + b"A\0B\0"


class Audit(unittest.TestCase):
    def match_oracle(self, path, start=None, end=None):
        with path.open("rb") as f:
            independent = ZoneInfo.from_file(f)
        table, _, _ = load(path)
        rows = list(describe(table,start,end))
        for row in rows:
            for shift, field, label in [(-1,"before","last_local"),(0,"after","first_local")]:
                stamp = row["epoch"]+shift
                dt = datetime.fromtimestamp(stamp,timezone.utc).astimezone(independent)
                self.assertEqual(row[field]["offset"], dt.utcoffset().total_seconds())
                self.assertEqual(row[label], dt.replace(tzinfo=None).isoformat())
                self.assertEqual(row[field]["name"],dt.tzname())
        return rows

    def test_portable_fixture(self):
        rows = self.match_oracle(FIXTURE)
        self.assertEqual([r["change_seconds"] for r in rows],[1800,-1800]*3)

    def test_installed_zones(self):
        root=Path("/usr/share/zoneinfo")
        if not all((root/name).is_file() for name in ("UTC","Australia/Lord_Howe","Pacific/Apia")):
            self.skipTest("system tzdata unavailable")
        self.assertEqual(self.match_oracle(root/"UTC"),[])
        self.assertEqual([r["change_seconds"] for r in self.match_oracle(root/"Australia/Lord_Howe",1704067200,1735689600)],[-1800,1800])
        self.assertIn(86400,[r["change_seconds"] for r in self.match_oracle(root/"Pacific/Apia",1293840000,1325376000)])

    def test_clipping_uses_prior_type(self):
        table,_=parse(tiny((10,20,30),(1,0,1)))
        rows=list(describe(table,20,30))
        self.assertEqual([(r["epoch"],r["change_seconds"]) for r in rows],[(20,-1800)])

    def test_authoritative_wide_table(self):
        data=tiny(version=b"3")+tiny((2**40,),version=b"3",width=8)+b"\n\n"
        row,=describe(parse(data)[0])
        self.assertEqual(row["epoch"],2**40)
        self.assertIsNone(row["utc"])

    def test_corruption(self):
        fixture=FIXTURE.read_bytes()
        invalid=[tiny(labels=(2,)),tiny((1,0),(1,0)),tiny()+b"x",
                 tiny()[:-1]+b"x", fixture[:-1], fixture.replace(b"TZif2",b"TZif3",1)]
        invalid += [fixture[:i] for i in range(len(fixture))]
        for data in invalid:
            with self.assertRaises(Invalid):
                parse(data)


if __name__ == "__main__":
    unittest.main()
