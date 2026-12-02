"""Cross-check installed POSIX zone files at three historical/table/footer probes."""
from collections import Counter
from datetime import timedelta, timezone
import io
from pathlib import Path
import sys
from zoneinfo import ZoneInfo, available_timezones

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tzif import EPOCH, Zone, civil_us, load_bytes, stamp

def main():
    counts = Counter()
    for key in sorted(available_timezones()):
        if key.startswith(("right/", "posix/")) or key == "localtime":
            continue
        _, data = load_bytes(key, None)
        zone = Zone(key, data)
        ref = ZoneInfo.from_file(io.BytesIO(data))
        for value in ("1900-06-01T12:34", "2024-03-31T01:15", "2080-11-03T01:15"):
            local = civil_us(value)
            wall = EPOCH + timedelta(microseconds=local)
            expected = set()
            for fold in (0, 1):
                utc = wall.replace(tzinfo=ref, fold=fold).astimezone(timezone.utc)
                if utc.astimezone(ref).replace(tzinfo=None) == wall:
                    expected.add(utc.isoformat().replace("+00:00", "Z"))
            found, uncertain = zone.invert(local)
            if uncertain:
                counts["unspecified"] += 1
            else:
                if {stamp(c.utc) for c in found} != expected:
                    raise AssertionError((key, value, expected, found))
                counts["agree"] += 1
        counts["zones"] += 1
    print(dict(counts))

if __name__ == "__main__":
    main()
