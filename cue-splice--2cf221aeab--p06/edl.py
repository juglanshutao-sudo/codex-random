"""Read one video reel of frame-preserving cuts from CMX 3600."""
import hashlib


def load_edl(path, clock, reel):
    raw = path.read_bytes()
    expected_fcm = "DROP FRAME" if clock.drop else "NON-DROP FRAME"
    found_fcm = False
    seen = set()
    segments = []
    for line_no, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith(("TITLE:", "*")):
            continue
        if line.startswith("FCM:"):
            if line[4:].strip() != expected_fcm or found_fcm:
                raise ValueError(f"{path}:{line_no}: invalid/conflicting FCM for chosen clock")
            found_fcm = True
            continue
        fields = line.split()
        if len(fields) != 8:
            raise ValueError(f"{path}:{line_no}: expected a video cut with four timecodes")
        event, source, track, transition, *labels = fields
        if not event.isascii() or not event.isdigit() or event in seen:
            raise ValueError(f"{path}:{line_no}: invalid or duplicate event ID")
        seen.add(event)
        if track != "V" or transition != "C":
            raise ValueError(f"{path}:{line_no}: only straight video cuts are supported")
        if not found_fcm:
            raise ValueError(f"{path}:{line_no}: event before FCM")
        # Some CMX writers use colons on all events and declare DF only in FCM.
        if clock.drop:
            labels = [label[:-3] + ";" + label[-2:] if label[-3:-2] == ":" else label
                      for label in labels]
        a, b, c, d = labels
        end = "24:00:00" + (";" if clock.drop else ":") + "00"
        try:
            sa, da = clock.parse(a), clock.parse(c)
            sb, db = (clock.day if t == end else clock.parse(t) for t in (b, d))
            if sb <= sa or sb - sa != db - da:
                raise ValueError("empty, reversed, or duration-changing cut")
        except ValueError as exc:
            raise ValueError(f"{path}:{line_no}: {exc}") from exc
        segments.append((line_no, event, source, sa, sb, da, db, a, b, c))
    previous_end = 0
    for line_no, _, _, _, _, start, stop, *_ in sorted(segments, key=lambda r: r[5]):
        if start < previous_end:
            raise ValueError(f"{path}:{line_no}: overlapping record edits")
        previous_end = stop
    rows = [(n, (event, a, b, c)) for n, event, source, _, _, _, _, a, b, c in segments
            if source == reel]
    if not rows:
        raise ValueError(f"{path}: no video cut for reel {reel!r}")
    return rows, hashlib.sha256(raw).hexdigest()
