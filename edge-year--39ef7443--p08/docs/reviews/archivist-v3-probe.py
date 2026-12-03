"""Read Kodak TI-2660 printed p2 rows through the installed program's JSON CLI."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
app = Path(sys.argv[1]).resolve() / "edge_year.py"
with tempfile.TemporaryDirectory() as folder:
    p = Path(folder) / "case.json"
    for country, rows in [("FR", "HHH HSH SHH HHS SSH HSS"), ("DE", "SSS OSO SOO OOS SOS SSO")]:
        for year, symbols in enumerate(rows.split(), 1934):
            for gap, months in [("1/16", [1, 6]), ("3/16", [7, 12]), ("1/8", None)]:
                observation = dict(id="e", manufacturer="Kodak", gauge_mm=16, origin=country, mark=symbols, mark_format="symbols", attribution="carrier", source="TI-2660 p2", film_m_gap=dict(inches=gap, verified=True, source="independent synthetic ruler reading"))
                p.write_text(json.dumps(dict(case="printed chart", observations=[observation])))
                row = json.loads(subprocess.check_output([sys.executable, str(app), str(p), "--json"]))["results"][0]
                assert row["years"] == [year] and row["surviving"][0]["within_year"]["months"] == months, (year,symbols,gap,row)
            print(country,year,symbols,"1/16 and 3/16 correct; 1/8 undetermined")
    text = p.read_text().replace('"verified": true', '"verified": true, "verified": false')
    p.write_text(text)
    r = subprocess.run([sys.executable,str(app),str(p),"--json"],capture_output=True)
    assert r.returncode == 2 and not r.stdout
    print("Contradictory nested verification -> code 2; stdout empty.")
