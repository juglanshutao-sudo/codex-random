"""Optional archive-level comparison; supply the original 2026 NOAA ZIP locally."""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import column

path = Path(sys.argv[1])
counts = Counter()
reasons = Counter()
matched = {}
with zipfile.ZipFile(path) as archive, archive.open("AQM00091765-data.txt") as member:
    for header, rows in column.soundings(io.TextIOWrapper(member, encoding="ascii")):
        result = column.report(header, rows, 1000, 500, 100, [850, 700])
        counts[result["status"]] += 1
        reasons.update({s["reason"] for s in result["intervals"] if s["kind"] == "gap"})
        if header["utc"] in ("2026-01-01T00", "2026-05-05T00"):
            matched[header["utc"]] = dict(header_line=header["header_line"],
                                           declared=header["declared_levels"],
                                           covered_hpa=result["covered_hpa"],
                                           supported_pw_mm=result["supported_pw_mm"],
                                           column_pw_mm=result["column_pw_mm"])
print(json.dumps(dict(zip_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                      launches=sum(counts.values()), statuses=counts,
                      affected_launches_per_gap_reason=reasons, matched=matched), indent=2))
