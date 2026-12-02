import json
import subprocess
import sys
import unittest
from pathlib import Path

import lineage as lg

HERE = Path(__file__).parent
UID = "urn:uuid:de3cbb73-bfe9-4ad2-b617-2e112260684d"


def card(*fields, uid=UID):
    return ("BEGIN:VCARD\nVERSION:4.0\nUID:"+uid+"\nFN:Demo\n"+"\n".join(fields)+"\nEND:VCARD\n").encode()


def compare(a,b):
    return lg.audit(a,b)


class LineageTests(unittest.TestCase):
    def test_pid_requires_unquoted_decimal_components(self):
        normal = card("EMAIL;PID=1.2:a", "CLIENTPIDMAP:2;urn:x:y")
        quoted = card('EMAIL;PID="1.2";TYPE="work":b', "CLIENTPIDMAP:2;urn:x:y")
        report = compare(normal, quoted)
        self.assertEqual(report["counts"], {"left-only": 1, "unresolved": 1})
        self.assertEqual([item["code"] for item in report["diagnostics"]], ["invalid-pid"])

    def test_rfc_multisource(self):
        report=compare(*( (HERE/"examples"/f"rfc-{s}.vcf").read_bytes() for s in ("left","right")))
        event,=report["events"]
        self.assertEqual(event["status"], "modified")
        self.assertEqual(event["shared"], [["5","urn:uuid:3eef374e-7179-4196-a914-27358c3e6527"]])

    def test_transitive_ambiguity_has_direct_line_witnesses(self):
        a = card("EMAIL;PID=1.1,2.1:left", "CLIENTPIDMAP:1;urn:x:y")
        b = card("EMAIL;PID=1.2:right1", "EMAIL;PID=2.2:right2", "CLIENTPIDMAP:2;urn:x:y")
        report = compare(a, b)
        event, = report["events"]
        self.assertEqual(event["status"], "ambiguous")
        self.assertEqual([(w["pid"], w["left"], w["right"]) for w in event["identity_witnesses"]],
                         [("1", [5], [5]), ("2", [5], [6])])
        self.assertIn("right lines [6]", lg.render(report))

    def test_number_collision_does_not_match(self):
        a=card("EMAIL;PID=1.1:equal","CLIENTPIDMAP:1;urn:example:a")
        b=a.replace(b"urn:example:a",b"urn:example:b")
        self.assertEqual({r["status"] for r in compare(a,b)["events"]},{"left-only","right-only"})

    def test_partial_pid_with_repeated_params(self):
        a=card("EMAIL;PID=4.6;PID=2.1:a","CLIENTPIDMAP:1;urn:x:y")
        b=card("EMAIL;PID=2.5:a","CLIENTPIDMAP:5;urn:x:y")
        report=compare(a,b)
        self.assertEqual(report["events"][0]["status"],"unchanged")
        self.assertIn("unmapped-source",{d["code"] for d in report["diagnostics"]})

    def test_branch_conflict(self):
        a=card("EMAIL;PID=1.1,2.1:a","CLIENTPIDMAP:1;urn:x:y")
        b=card("EMAIL;PID=1.2:b","EMAIL;PID=2.2:c","CLIENTPIDMAP:2;urn:x:y")
        event,=compare(a,b)["events"]
        self.assertEqual((event["status"],len(event["right"])),("ambiguous",2))

    def test_duplicate_alias_and_unmapped(self):
        a=card("EMAIL;PID=2.1:a","CLIENTPIDMAP:1;urn:example:a","CLIENTPIDMAP:1;urn:example:b")
        b=card("TEL;PID=4:abc")
        report=compare(a,b)
        self.assertTrue(all(e["status"]=="unresolved" for e in report["events"]))
        self.assertIn("conflicting-map",{d["code"] for d in report["diagnostics"]})

    def test_folding_before_utf8(self):
        a=card('item1.EMAIL;X-NOTE="has:colon;semi";PID=1.1:雪人',"CLIENTPIDMAP:1;urn:x:y")
        b=a.replace("雪".encode(),b"\xe9\r\n \x9b\xaa")
        self.assertEqual(compare(a,b)["events"][0]["status"],"unchanged")

    def test_parameter_change(self):
        a=card("EMAIL;PID=1.1;TYPE=work:a","CLIENTPIDMAP:1;urn:x:y")
        b=a.replace(b"TYPE=work",b"TYPE=home")
        self.assertEqual(compare(a,b)["events"][0]["status"],"modified")

    def test_uid_scope(self):
        a=card("EMAIL;PID=1.1:a","CLIENTPIDMAP:1;urn:x:y")
        report=compare(a,a.replace(UID.encode(),b"urn:example:other"))
        self.assertEqual(len(report["cards"]),2)
        self.assertFalse(any(e["shared"] for e in report["events"]))

    def test_duplicate_uid_fails(self):
        a=card("EMAIL;PID=1:a")
        with self.assertRaisesRegex(lg.InputError,"duplicate UID"):
            compare(a+a,a)

    def test_uris(self):
        self.assertEqual(lg.uri_key("HTTPS://ExAmple.org:443/a/../%7Eme"),"https://example.org/~me")
        self.assertNotEqual(lg.uri_key("https://a/%2F"),lg.uri_key("https://a//"))
        self.assertNotEqual(lg.uri_key("https://a/?"),lg.uri_key("https://a/"))
        self.assertNotEqual(lg.uri_key("urn:x:A"),lg.uri_key("urn:x:a"))
        for bad in ["a b","urn:%zz","http://[","://","https://a:xx/a"]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                lg.uri_key(bad)

    def test_bad_input(self):
        for bad in (b"junk",b"",card("EMAIL:x").replace(b"VERSION:4.0",b"VERSION:3.0"),
                    card("EMAIL:x").replace(b"END:VCARD\n",b"")):
            with self.assertRaises(lg.InputError):
                compare(bad,bad)

    def test_cli_json_and_strict(self):
        args=[sys.executable,str(HERE/"lineage.py"),str(HERE/"examples/sync-left.vcf"),str(HERE/"examples/sync-right.vcf"),"--json","--strict"]
        run=subprocess.run(args,capture_output=True)
        self.assertEqual(run.returncode,1)
        self.assertEqual(json.loads(run.stdout)["counts"]["modified"],1)

if __name__=="__main__":
    unittest.main()
