"""Independent CLI replay. Argument is the directory of the P09 revision."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def book(fields):
    lines = ["BEGIN:VCARD", "VERSION:4.0", "UID:urn:example:p16", "FN:Audit", *fields, "END:VCARD", ""]
    return "\r\n".join(lines).encode()


with tempfile.TemporaryDirectory() as tmp:
    left, right = (Path(tmp) / s for s in ("left.vcf", "right.vcf"))
    left.write_bytes(book(["CLIENTPIDMAP:6;https://q.example/author", "EMAIL;PID=17.6:old@example.org",
                           "TEL;PID=17.6;VALUE=uri:tel:+12125550101"]))
    canonical = ["CLIENTPIDMAP:2;HTTPS://Q.EXAMPLE:443/%61uthor", "EMAIL;PID=17.2:new@example.org",
                 "TEL;PID=17.2;VALUE=uri:tel:+12125550101"]
    def check(name, fields):
        right.write_bytes(book(fields))
        p = subprocess.run([sys.executable, str(Path(sys.argv[1]) / "lineage.py"), str(left), str(right),
                            "--strict", "--json"], capture_output=True)
        result = json.loads(p.stdout)
        print(name, p.returncode, result["counts"], [d["code"] for d in result["diagnostics"]])
        return p.returncode, result
    status, result = check("renumber", canonical)
    assert status == 0 and result["counts"] == {"modified": 1, "unchanged": 1}
    status, result = check("collision", canonical + ["EMAIL;PID=17.2:other@example.org"])
    assert status == 1 and result["counts"] == {"ambiguous": 1, "unchanged": 1}
    status, result = check("quoted PID", [s.replace("PID=17.2:", 'PID="17.2":') for s in canonical])
