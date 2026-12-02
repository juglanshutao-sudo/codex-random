"""Asset Turn domain model. Times are whole UTC epoch minutes."""
from datetime import datetime, timezone


def minute(value):
    stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if stamp.utcoffset() is None or stamp.second or stamp.microsecond:
        raise ValueError("use a whole minute with timezone, e.g. 2030-05-04T09:00Z")
    return int(stamp.timestamp() // 60)


def label(value):
    return datetime.fromtimestamp(value * 60, timezone.utc).strftime('%Y-%m-%dT%H:%MZ')


def need(condition, message):
    if not condition:
        raise ValueError(message)


class Counter:
    def __init__(self):
        self.assets = {}
        self.kits = {}
        self.bookings = {}
        self.plans = {}
        self.clock = None
        self.events = []

    def emit(self, kind, target, **details):
        self.events.append(dict(event=kind, target=target, **details))

    def item(self, serial):
        need(serial in self.assets, f"unknown asset: {serial}")
        return self.assets[serial]

    def booking(self, key, *states):
        need(key in self.bookings, f"unknown booking: {key}")
        row = self.bookings[key]
        need(row['state'] in states, f"{key} is {row['state']}; expected {' or '.join(states)}")
        return row

    def conflicts(self, row, *, ignore=None):
        reasons = []
        # At or after the requested start a waiting borrower can collect now.
        start = max(row['start'], self.clock)
        for serial in row['items']:
            asset = self.item(serial)
            if asset['repair']:
                reasons.append(f"{serial}: repair ({asset['repair']})")
            if asset['ready'] is not None and start < asset['ready']:
                reasons.append(f"{serial}: cleaning until {label(asset['ready'])}")
            for key, other in self.bookings.items():
                if key == ignore or serial not in other['items']:
                    continue
                status = other['state']
                if status == 'out' and serial not in other['outstanding']:
                    continue
                if status not in ('reserved', 'out'):
                    continue
                if status == 'out' and self.clock >= other['end']:
                    reasons.append(f"{serial}: overdue with {key}")
                elif start < other['end'] + asset['clean'] and other['start'] < row['end'] + asset['clean']:
                    reasons.append(f"{serial}: reserved by {key}")
        return reasons

    def reconcile(self):
        for key, row in self.bookings.items():
            if row['state'] in ('reserved', 'waiting') and row['end'] <= self.clock:
                row['state'] = 'expired'
                self.emit('expired', key)
        # An actual return, repair or overdue loan can invalidate future promises.
        for key, row in self.bookings.items():
            if row['state'] == 'reserved':
                reasons = self.conflicts(row, ignore=key)
                if reasons:
                    row['state'] = 'waiting'
                    self.emit('displaced', key, reasons=reasons)
        for key, row in self.bookings.items():
            if row['state'] == 'waiting' and not self.conflicts(row, ignore=key):
                row['state'] = 'reserved'
                self.emit('promoted', key)

    def apply(self, at, op, args):
        now = minute(at)
        need(self.clock is None or now >= self.clock, "counter time cannot move backwards")
        self.clock = now
        self.events = []
        self.reconcile()
        handlers = {'asset': self.add_asset, 'kit': self.add_kit, 'reserve': self.reserve,
                    'adjust': self.adjust, 'checkout': self.checkout, 'return': self.checkin,
                    'quarantine': self.quarantine, 'repair': self.repair, 'cancel': self.cancel,
                    'tick': self.tick, 'plan': self.save_plan, 'book-plan': self.book_plan}
        need(op in handlers, f"unknown operation: {op}")
        handlers[op](**args)
        self.reconcile()
        return list(self.events)

    def tick(self):
        self.emit('clock', label(self.clock))

    def add_asset(self, serial, clean):
        need(serial.strip() and serial not in self.kits and serial not in self.assets, "duplicate or empty asset ID")
        need(type(clean) is int and 0 <= clean <= 525600, "cleaning minutes must be between 0 and 525600")
        self.assets[serial] = dict(clean=clean, ready=None, repair=None)
        self.emit('asset-added', serial, clean=clean)

    def add_kit(self, name, items):
        need(name.strip() and name not in self.kits and name not in self.assets, "duplicate or empty kit ID")
        need(items and len(items) == len(set(items)), "kit requires distinct serials")
        for serial in items:
            self.item(serial)
        self.kits[name] = sorted(items)
        self.emit('kit-added', name, items=sorted(items))

    def window(self, start, end):
        lo, hi = minute(start), minute(end)
        need(self.clock <= lo < hi, "start must be at or after the counter time and before end")
        return lo, hi

    def items_for(self, target):
        if target in self.kits:
            return self.kits[target]
        self.item(target)
        return [target]

    def find_slot(self, target, duration, start, end):
        from planner import availability
        return availability(self, target, duration, start, end)

    def save_plan(self, name, target, duration, start, end, revision=0):
        need(isinstance(name, str) and name.strip(), "plan name required")
        current = self.plans.get(name)
        expected = current['revision'] if current else 0
        need(type(revision) is int and revision == expected,
             f"plan revision conflict: current revision {expected}")
        result = self.find_slot(target, duration, start, end)
        self.plans[name] = dict(revision=revision+1, result=result)
        self.emit('plan-saved', name, **self.plans[name])

    def book_plan(self, name, revision, key, person):
        need(name in self.plans, f"unknown plan: {name}")
        plan = self.plans[name]
        need(type(revision) is int and revision == plan['revision'], "stale plan revision")
        result = plan['result']
        slot = result['earliest']
        need(slot, "plan has no available start; revise it after conditions change")
        try:
            self.reserve(key, person, result['target'], **slot)
        except ValueError as exc:
            raise ValueError(f"plan could not be booked: {exc}") from exc
        self.emit('plan-booked', name, revision=revision, booking=key)

    def reserve(self, key, person, target, start, end, wait=False):
        need(key.strip() and key not in self.bookings, "duplicate or empty booking ID")
        need(person.strip(), "borrower required")
        items = self.items_for(target)
        lo, hi = self.window(start, end)
        row = dict(person=person, target=target, items=list(items), start=lo, end=hi,
                   state='reserved', outstanding=[])
        reasons = self.conflicts(row)
        if reasons:
            need(wait, ', '.join(reasons))
            row['state'] = 'waiting'
        self.bookings[key] = row
        self.emit(row['state'], key, items=list(items), reasons=reasons)

    def adjust(self, key, start, end):
        row = self.booking(key, 'reserved', 'waiting')
        lo, hi = self.window(start, end)
        reasons = self.conflicts(dict(row, start=lo, end=hi), ignore=key)
        need(not reasons, ', '.join(reasons))
        old = [label(row['start']), label(row['end'])]
        row.update(start=lo, end=hi, state='reserved')
        self.emit('adjusted', key, old=old, new=[label(lo), label(hi)])

    def checkout(self, key):
        row = self.booking(key, 'reserved')
        need(row['start'] <= self.clock < row['end'], "outside pickup window")
        reasons = self.conflicts(row, ignore=key)
        need(not reasons, ', '.join(reasons))
        row.update(state='out', outstanding=list(row['items']))
        self.emit('checked-out', key, person=row['person'], items=list(row['items']))

    def checkin(self, key, serial, damage=None):
        row = self.booking(key, 'out')
        need(serial in row['outstanding'], f"{serial} is not outstanding on {key}")
        need(damage is None or damage.strip(), "damage reason cannot be empty")
        asset = self.item(serial)
        row['outstanding'].remove(serial)
        asset.update(ready=self.clock + asset['clean'], repair=damage)
        self.emit('returned', key, serial=serial, ready=label(asset['ready']), damage=damage)
        if not row['outstanding']:
            row['state'] = 'closed'
            self.emit('closed', key)

    def quarantine(self, serial, reason):
        asset = self.item(serial)
        need(reason.strip() and not asset['repair'], "reason required and asset must be serviceable")
        need(all(serial not in row['outstanding'] for row in self.bookings.values()), "return checked-out item with --damage first")
        asset['repair'] = reason
        self.emit('quarantined', serial, reason=reason)

    def repair(self, serial):
        asset = self.item(serial)
        need(asset['repair'], "asset is not in repair")
        self.emit('repaired', serial, reason=asset['repair'])
        asset['repair'] = None

    def cancel(self, key):
        self.booking(key, 'reserved', 'waiting')['state'] = 'cancelled'
        self.emit('cancelled', key)

    def report(self):
        assets = {}
        for serial, item in self.assets.items():
            holder = next((key for key, row in self.bookings.items() if serial in row['outstanding']), None)
            ready = item['ready']
            status = 'out' if holder else 'repair' if item['repair'] else 'cleaning' if ready is not None and ready > self.clock else 'available'
            assets[serial] = dict(item, status=status, holder=holder, ready=label(ready) if ready is not None else None)
        bookings = {}
        for key, row in self.bookings.items():
            bookings[key] = dict(row, start=label(row['start']), end=label(row['end']),
                                 reasons=self.conflicts(row, ignore=key) if row['state'] == 'waiting' else [])
        return dict(at=label(self.clock) if self.clock is not None else None,
                    assets=assets, kits=self.kits, bookings=bookings)
