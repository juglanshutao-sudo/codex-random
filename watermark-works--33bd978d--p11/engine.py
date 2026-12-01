"""A single-partition, integer event-time tumbling window operator."""
from dataclasses import asdict, dataclass


def integer(value, name):
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer")
    return value


def fields(row, names):
    if not isinstance(row, dict) or set(row) != set(names.split()):
        raise ValueError(f"expected fields: {names}")


def key_text(value):
    if not isinstance(value, str) or not value:
        raise ValueError("key must be a nonempty string")
    return value


@dataclass
class Bucket:
    count: int = 0
    total: int = 0
    revision: int = 0


class Engine:
    def __init__(self, width=10, grace=5):
        self.width = integer(width, "width")
        self.grace = integer(grace, "grace")
        if width <= 0 or grace < 0:
            raise ValueError("width must be positive and grace nonnegative")
        self.watermark = None
        self.offset = 0
        self.buckets = {}

    def pane(self, slot, bucket, phase):
        start, key = slot
        bucket.revision += 1
        return dict(at=self.offset, kind="pane", phase=phase, key=key,
                    start=start, end=start + self.width, **asdict(bucket))

    def apply(self, row):
        op = row.get("op") if isinstance(row, dict) else None
        if op == "watermark":
            fields(row, "op time")
            time = integer(row["time"], "time")
            if self.watermark is not None and time < self.watermark:
                raise ValueError("watermark moved backward")
            self.offset += 1
            self.watermark = time
            out = []
            for slot, bucket in sorted(self.buckets.items()):
                end = slot[0] + self.width
                if time >= end and bucket.revision == 0:
                    out.append(self.pane(slot, bucket, "on_time"))
                if time >= end + self.grace:
                    del self.buckets[slot]
            return out
        if op != "event":
            raise ValueError("op must be event or watermark")
        fields(row, "op time key value")
        time = integer(row["time"], "time")
        value = integer(row["value"], "value")
        key = key_text(row["key"])
        self.offset += 1
        start = (time // self.width) * self.width
        end = start + self.width
        wm = self.watermark
        if wm is not None and wm >= end + self.grace:
            return [dict(at=self.offset, kind="late", key=key, start=start, end=end,
                         watermark=wm, event_time=time, value=value)]
        slot = (start, key)
        bucket = self.buckets.setdefault(slot, Bucket())
        bucket.count += 1
        bucket.total += value
        if wm is not None and wm >= end:
            return [self.pane(slot, bucket, "late_update")]
        return []

    def state(self):
        return dict(width=self.width, grace=self.grace, watermark=self.watermark,
                    offset=self.offset,
                    windows=[dict(start=start, key=key, **asdict(bucket))
                             for (start, key), bucket in sorted(self.buckets.items())])

    @classmethod
    def restore(cls, data):
        fields(data, "width grace watermark offset windows")
        obj = cls(data["width"], data["grace"])
        wm = data["watermark"]
        if wm is not None:
            integer(wm, "watermark")
        obj.watermark = wm
        obj.offset = integer(data["offset"], "offset")
        if obj.offset < 0 or not isinstance(data["windows"], list):
            raise ValueError("invalid snapshot offset/windows")
        events = 0
        for entry in data["windows"]:
            fields(entry, "start key count total revision")
            start = integer(entry["start"], "start")
            slot = (start, key_text(entry["key"]))
            bucket = Bucket(**{f: integer(entry[f], f) for f in ("count", "total", "revision")})
            end = start + obj.width
            expired = wm is not None and wm >= end + obj.grace
            fired = wm is not None and wm >= end
            if (start % obj.width or slot in obj.buckets or expired or bucket.count < 1
                    or not 0 <= bucket.revision <= bucket.count or fired != (bucket.revision > 0)):
                raise ValueError("inconsistent window in snapshot")
            obj.buckets[slot] = bucket
            events += bucket.count
        if events + int(wm is not None) > obj.offset:
            raise ValueError("snapshot has more observations than consumed records")
        return obj
