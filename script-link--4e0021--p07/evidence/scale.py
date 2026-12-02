"""Run the actual JSON CLI in isolated processes and verify each exported record (Linux)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
NS = "http://www.loc.gov/MARC21/slim"
RECORD = """<record><controlfield tag="001">{}</controlfield>
<datafield tag="880" ind1="0" ind2="0"><subfield code="6">245-01/Hans</subfield><subfield code="a">桥边</subfield></datafield>
<datafield tag="245" ind1="0" ind2="0"><subfield code="6">880-01</subfield><subfield code="a">Qiáo biān</subfield></datafield></record>
"""

def verify(path, count):
    # This benchmark reads the published pretty-JSON layout one record at a time.
    with path.open(encoding="utf-8") as f:
        head = []
        for line in f:
            if line == '  "records": [\n':
                break
            head.append(line)
        summary = json.loads("".join(head) + '  "records": []}')["summary"]
        assert summary == dict(records=count, participating_fields=2*count, paired_groups=count,
                               intentional_00=0, diagnostics=0)
        for i in range(1, count+1):
            chunks = []
            end = '    }\n' if i == count else '    },\n'
            for line in f:
                if line == end:
                    break
                chunks.append(line)
            else:
                raise ValueError(f"truncated record {i}")
            r = json.loads("".join(chunks) + "}")
            prefix = f"/m:collection/m:record[{i}]"
            alt, base = r["fields"]
            assert r["control_numbers"] == [f"scale-{i}"]
            assert r["path"] == prefix and r["datafield_count"] == 2
            assert [alt["path"], base["path"]] == [prefix+"/m:datafield[1]", prefix+"/m:datafield[2]"]
            assert [alt["subfields"][1]["value"],base["subfields"][1]["value"]] == ["桥边", "Qiáo biān"]
            assert r["groups"] == [dict(occurrence="01", regular=[base["path"]], alternates=[alt["path"]], status="paired")]
            assert r["diagnostics"] == []
        assert f.read() == "  ]\n}\n"

def measure(program, count):
    with tempfile.TemporaryDirectory(prefix="script-link-scale-") as folder:
        source, output = (Path(folder)/p for p in ("input.xml", "report.json"))
        with source.open("w", encoding="utf-8") as f:
            f.write(f'<collection xmlns="{NS}">\n')
            for i in range(1, count+1):
                f.write(RECORD.format(f"scale-{i}"))
            f.write("</collection>")
        start = time.monotonic()
        p = subprocess.Popen([sys.executable, str(program), str(source), "--format", "json", "-o", str(output)])
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        if p.returncode:
            raise RuntimeError(f"CLI exited {p.returncode}")
        seconds = round(time.monotonic()-start, 3)
        verify(output, count)
        with output.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        return dict(records=count, input_bytes=source.stat().st_size, output_bytes=output.stat().st_size,
                    peak_rss_kib=usage.ru_maxrss, wall_seconds=seconds, verified_records=count, output_sha256=digest)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, default=ROOT/"script_link.py")
    parser.add_argument("--records", type=int, nargs="+", default=[120, 1200, 12000])
    args = parser.parse_args()
    if any(count < 1 for count in args.records):
        parser.error("use positive record counts")
    print(json.dumps([measure(args.program, count) for count in args.records], indent=2))
