"""A single-partition, integer event-time tumbling window operator."""
from dataclasses import asdict, dataclass
from heapq import heappop, heappush

from records import config, fields, integer, key_text, validate


@dataclass
class Bucket:
    count: int = 0
    total: int = 0
    revision: int = 0


class Engine:
    def __init__(self, width=10, grace=5):
        config(width, grace)
        self.width = width
        self.grace = grace
        self.watermark = None
        self.offset = 0
        self.buckets = {}
        self.pending = []
        self.retiring = []

    def index_window(self, slot, bucket):
        self.buckets[slot] = bucket
        # Both deadlines are monotonic in start; the key breaks emission ties.
        if self.watermark is None or self.watermark < slot[0] + self.width:
            heappush(self.pending, slot)
        heappush(self.retiring, slot)

    def pane(self, slot, bucket, phase):
        start, key = slot
        bucket.revision += 1
        return dict(at=self.offset, kind="pane", phase=phase, key=key,
                    start=start, end=start + self.width, **asdict(bucket))

    def apply(self, row):
        validate(row)
        time = row["time"]
        if row["op"] == "watermark":
            if self.watermark is not None and time < self.watermark:
                raise ValueError("watermark moved backward")
            self.offset += 1
            self.watermark = time
            out = []
            while self.pending and self.pending[0][0] + self.width <= time:
                slot = heappop(self.pending)
                out.append(self.pane(slot, self.buckets[slot], "on_time"))
            while self.retiring and self.retiring[0][0] + self.width + self.grace <= time:
                del self.buckets[heappop(self.retiring)]
            return out
        value = row["value"]
        key = row["key"]
        self.offset += 1
        start = (time // self.width) * self.width
        end = start + self.width
        wm = self.watermark
        if wm is not None and wm >= end + self.grace:
            return [dict(at=self.offset, kind="late", key=key, start=start, end=end,
                         watermark=wm, event_time=time, value=value)]
        slot = (start, key)
        bucket = self.buckets.get(slot)
        if bucket is None:
            bucket = Bucket()
            self.index_window(slot, bucket)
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
            obj.index_window(slot, bucket)
            events += bucket.count
        if events + int(wm is not None) > obj.offset:
            raise ValueError("snapshot has more observations than consumed records")
        return obj
