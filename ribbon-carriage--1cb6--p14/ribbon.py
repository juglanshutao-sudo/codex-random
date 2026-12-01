"""A 9-pin ESC/P graphics carriage. Coordinates are integer 1/2160 inch ticks."""
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass

UNIT = 2160
PIN_STEP = UNIT // 72
DEFAULT_FEED = UNIT // 6
DENSITIES = {0:60, 1:120, 4:80, 5:72, 6:90, 7:144}
MAX_INPUT = 65536
MAX_PAGES = 64


@dataclass(frozen=True)
class Paper:
    width: int = 8
    height: int = 11

    def __post_init__(self):
        if not (1 <= self.width <= 14 and 1 <= self.height <= 14):
            raise ValueError('Printable dimensions must be whole inches from 1 through 14')


class Job:
    def __init__(self, data, paper):
        self.data = data
        self.paper = paper
        self.x = self.y = 0
        self.page = 1
        self.feed = DEFAULT_FEED
        self.marks = defaultdict(Counter)
        self.ejected = 0
        self.events = []
        self.starts = []
        self.warnings = []
        self.error = None

    def position(self):
        return [self.page, self.x, self.y, self.feed]

    def form_feed(self):
        self.ejected = self.page
        self.page += 1
        self.x = self.y = 0

    def issue(self, code, offset, **detail):
        self.error = dict(code=code, offset=offset, **detail)

    def graphics(self, start):
        data = self.data
        if len(data) < start + 5:
            self.issue('truncated-header', len(data), missing=start + 5 - len(data))
            return len(data), {}
        mode, lo, hi = data[start+2:start+5]
        count = lo + 256 * hi
        header = dict(mode=mode, columns=count)
        if mode not in DENSITIES:
            self.issue('unsupported-mode', start+2, mode=mode)
            return start+5, header
        if hi > 31:
            self.issue('invalid-column-count', start+4, maximum=8191)
            return start+5, header
        payload = start + 5
        end = payload + count
        if len(data) < end:
            self.issue('truncated-payload', len(data), expected=count, available=len(data)-payload)
            return len(data), header

        pitch = UNIT // DENSITIES[mode]
        width = self.paper.width * UNIT
        height = self.paper.height * UNIT
        first_clipped = None
        bottom_dots = 0
        for offset in range(payload, end):
            mask = data[offset]
            if self.x >= width:
                if first_clipped is None:
                    first_clipped = offset
                continue
            for pin in range(8):
                if mask & (128 >> pin):
                    y = self.y + pin * PIN_STEP
                    if y < height:
                        self.marks[self.page][self.x,y] += 1
                    else:
                        bottom_dots += 1
            self.x = min(width, self.x + pitch)
        if first_clipped is not None:
            self.warnings.append(dict(code='right-margin', offset=first_clipped, columns=end-first_clipped))
        if bottom_dots:
            self.warnings.append(dict(code='bottom-margin', offset=start, clipped_hits=bottom_dots))
        return end, dict(**header, dpi=DENSITIES[mode], pitch=pitch, payload=payload)

    def inspect(self, offset):
        if not 0 <= offset < len(self.data):
            raise ValueError('Offset outside input file')
        event = self.events[bisect_right(self.starts, offset)-1]
        result = dict(offset=offset, byte=self.data[offset], event=event)
        if offset >= event['end']:
            return dict(offset=offset, byte=self.data[offset], role='unparsed-after-error')
        if event.get('payload', len(self.data)) <= offset:
            col = offset - event['payload']
            page, start_x, y, _ = event['before']
            x = start_x + col * event['pitch']
            pins = [pin+1 for pin in range(8) if self.data[offset] & (128 >> pin)]
            clipped = x >= UNIT * self.paper.width
            result.update(role='clipped-column' if clipped else 'column', column=col, page=page,
                          x=min(x, UNIT*self.paper.width), intended_x=x, pins=pins,
                          hits=[[x, y+(pin-1)*PIN_STEP] for pin in pins
                                if x < UNIT*self.paper.width and y+(pin-1)*PIN_STEP < UNIT*self.paper.height])
        else:
            fields = {'ESC *':['escape','opcode','mode','nL','nH'], 'ESC 3':['escape','opcode','n']}
            names = fields.get(event['op'], ['escape','opcode'] if event['op'].startswith('ESC') else ['control'])
            i = offset - event['start']
            result['role'] = names[i] if i < len(names) else 'uncommitted-payload'
        return result

    def strikes(self, page, x, y):
        """Find original payload offsets for a physical pin centre, in impact order."""
        if not 1 <= page <= self.page_count:
            raise ValueError('Page outside rendered job')
        if not (0 <= x < self.paper.width*UNIT and 0 <= y < self.paper.height*UNIT):
            raise ValueError('Point outside printable area')
        result = []
        for event in self.events:
            if 'payload' not in event or event['before'][0] != page:
                continue
            _, origin_x, origin_y, _ = event['before']
            col, x_remainder = divmod(x - origin_x, event['pitch'])
            pin, y_remainder = divmod(y - origin_y, PIN_STEP)
            if x_remainder or y_remainder or not (0 <= col < event['columns'] and 0 <= pin < 8):
                continue
            offset = event['payload'] + col
            mask = self.data[offset]
            if mask & (128 >> pin):
                result.append(dict(offset=offset, command_start=event['start'], mode=event['mode'],
                                   column=col, pin=pin+1, byte=mask))
        return result

    @property
    def page_count(self):
        return max(1, self.ejected, max(self.marks.keys(), default=0))

    def report(self):
        return dict(schema='ribbon-carriage/1', ticks_per_inch=UNIT, printable_inches=[self.paper.width,self.paper.height],
                    input_bytes=len(self.data), pages=self.page_count, position_fields=['page','x','y','line_feed'],
                    final_position=self.position(), events=self.events, warnings=self.warnings, error=self.error)


def decode(data, paper=Paper()):
    if len(data) > MAX_INPUT:
        raise ValueError(f'Input exceeds {MAX_INPUT} byte limit')
    job = Job(data, paper)
    start = 0
    while start < len(data) and job.error is None:
        before = job.position()
        byte = data[start]
        detail = {}
        end = start + 1
        if byte == 27:
            op = 'ESC'
            if end == len(data):
                job.issue('truncated-escape', end)
            else:
                sub = data[end]
                end += 1
                if sub == 42:
                    op = 'ESC *'
                    end, detail = job.graphics(start)
                elif sub == 51:
                    op = 'ESC 3'
                    if end == len(data):
                        job.issue('truncated-spacing', end)
                    else:
                        job.feed = data[end] * (UNIT // 216)
                        end += 1
                elif sub == 64:
                    op = 'ESC @'
                    job.x = 0
                    job.feed = DEFAULT_FEED
                elif sub == 50:
                    op = 'ESC 2'
                    job.feed = DEFAULT_FEED
                else:
                    job.issue('unknown-escape', end-1, opcode=sub)
        elif byte == 13:
            op = 'CR'
            job.x = 0
        elif byte in (10,12):
            op = 'LF' if byte == 10 else 'FF'
            if byte == 12 or job.y + job.feed >= paper.height * UNIT:
                if job.page == MAX_PAGES:
                    job.issue('page-limit', start, maximum=MAX_PAGES)
                else:
                    job.form_feed()
            else:
                job.x = 0
                job.y += job.feed
        else:
            op = 'unsupported'
            job.issue('unsupported-byte', start, byte=byte)
        job.starts.append(start)
        job.events.append(dict(start=start, end=end, op=op, before=before, after=job.position(), **detail))
        if job.error is not None:
            job.error['command_start'] = start
        start = end
    return job
