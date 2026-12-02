"""Finite integer arithmetic coding. Endpoints are inclusive."""

from bisect import bisect_right


class Model:
    def __init__(self, entries):
        self.entries = tuple(entries)
        self.symbols = []
        self.bounds = [0]
        self.intervals = {}
        for symbol, weight in self.entries:
            lower = self.bounds[-1]
            upper = lower + weight
            self.symbols.append(symbol)
            self.bounds.append(upper)
            self.intervals[symbol] = (lower, upper)
        self.total = self.bounds[-1]


class BitWriter:
    def __init__(self):
        self.data = bytearray()
        self.length = 0

    def append(self, bit):
        position = self.length % 8
        if position == 0:
            self.data.append(0)
        self.data[-1] |= bit << (7 - position)
        self.length += 1

    def emit(self, bit, follow):
        self.append(bit)
        for _ in range(follow):
            self.append(1 - bit)


def narrow(low, high, left, right, total):
    width = high - low + 1
    return low + width * left // total, low + width * right // total - 1


def zone(low, high, quarter):
    if high < 2 * quarter:
        return "E1", 0
    if low >= 2 * quarter:
        return "E2", 2 * quarter
    if quarter <= low and high < 3 * quarter:
        return "E3", quarter
    return None


def encode(data, model, precision=16, trace=None, window=None):
    """Return MSB-first bytes and meaningful bit count. trace receives records."""
    quarter = 1 << (precision - 2)
    low, high = 0, 4 * quarter - 1
    writer = BitWriter()
    pending = 0
    for index, symbol in enumerate(data):
        left, right = model.intervals[symbol]
        selected = trace is not None and (window is None or window[0] <= index < window[1])
        if selected:
            entry = dict(interval=[low, high], pending=pending, bit_cursor=writer.length)
        low, high = narrow(low, high, left, right, model.total)
        if selected:
            row = dict(kind="symbol", index=index, byte=symbol, entry=entry,
                       cumulative=[left, right], narrowed=[low, high], steps=[])
        while (step := zone(low, high, quarter)) is not None:
            name, offset = step
            first_bit = writer.length
            if name == "E3":
                pending += 1
            else:
                writer.emit(int(name == "E2"), pending)
                pending = 0
            low = (low - offset) * 2
            high = (high - offset) * 2 + 1
            if selected:
                row["steps"].append(dict(rule=name, after=[low, high], pending=pending,
                                         bit_range=[first_bit, writer.length]))
        if selected:
            row["exit"] = dict(interval=[low, high], pending=pending, bit_cursor=writer.length)
            trace(row)
    first_bit = writer.length
    writer.emit(int(low >= quarter), pending + 1)
    if trace and (window is None or window[1] == len(data)):
        trace(dict(kind="finish", interval=[low, high], deferred=pending,
                   bit_range=[first_bit, writer.length], bits=writer.length))
    return bytes(writer.data), writer.length


def decode(payload, bits, size, model, precision=16, trace=None, window=None):
    quarter = 1 << (precision - 2)
    low, high = 0, 4 * quarter - 1
    position = 0

    def read_bit():
        nonlocal position
        position += 1
        if position > bits:
            return 0
        i = position - 1
        return (payload[i // 8] >> (7 - i % 8)) & 1

    def state():
        return dict(interval=[low, high], tag=tag, bit_cursor=position,
                    payload_bits_read=min(bits, position), virtual_zeros=max(0, position - bits))

    tag = 0
    for _ in range(precision):
        tag = 2 * tag + read_bit()
    if trace:
        trace(dict(kind="prefill", state=state()))
    result = bytearray()
    for index in range(size):
        selected = trace is not None and (window is None or window[0] <= index < window[1])
        rank = ((tag - low + 1) * model.total - 1) // (high - low + 1)
        slot = bisect_right(model.bounds, rank) - 1
        symbol = model.symbols[slot]
        result.append(symbol)
        left, right = model.bounds[slot], model.bounds[slot + 1]
        if selected:
            row = dict(kind="symbol", index=index, byte=symbol, entry=state(), rank=rank,
                       cumulative=[left, right], steps=[])
        low, high = narrow(low, high, left, right, model.total)
        if selected:
            row["narrowed"] = [low, high]
        while (step := zone(low, high, quarter)) is not None:
            name, offset = step
            low = 2 * (low - offset)
            high = 2 * (high - offset) + 1
            incoming = read_bit()
            tag = 2 * (tag - offset) + incoming
            if selected:
                row["steps"].append(dict(rule=name, after=state(), read=dict(
                    index=position - 1, bit=incoming,
                    source="payload" if position <= bits else "virtual_zero")))
        if selected:
            row["exit"] = state()
            trace(row)
    if trace and (window is None or window[1] == size):
        trace(dict(kind="finish", decoded_bytes=size, stop_reason="declared_length", state=state()))
    return bytes(result)
